resource "aws_ecs_cluster" "this" {
  name = "${var.project}-ecs"
  setting { name = "containerInsights" value = "enabled" }
  tags = local.tags
}

resource "aws_iam_role" "task_exec" {
  name = "${var.project}-task-exec"
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks_assume.json
}

data "aws_iam_policy_document" "ecs_tasks_assume" {
  statement { actions = ["sts:AssumeRole"]
    principals { type = "Service" identifiers = ["ecs-tasks.amazonaws.com"] }
  }
}

resource "aws_iam_role_policy_attachment" "task_exec_attach" {
  role       = aws_iam_role.task_exec.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_security_group" "svc" {
  name        = "${var.project}-svc-sg"
  description = "Allow ALB to reach services"
  vpc_id      = module.vpc.vpc_id
  ingress { from_port = 8000 to_port = 8000 protocol = "tcp" security_groups = [aws_security_group.alb.id] }
  egress  { from_port = 0 to_port = 0 protocol = "-1" cidr_blocks = ["0.0.0.0/0"] }
  tags = local.tags
}

resource "aws_security_group" "alb" {
  name        = "${var.project}-alb-sg"
  description = "ALB ingress 80/443"
  vpc_id      = module.vpc.vpc_id
  ingress { from_port = 80  to_port = 80  protocol = "tcp" cidr_blocks = ["0.0.0.0/0"] }
  egress  { from_port = 0   to_port = 0   protocol = "-1" cidr_blocks = ["0.0.0.0/0"] }
  tags = local.tags
}

resource "aws_lb" "app" {
  name               = "${var.project}-alb"
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets            = module.vpc.public_subnets
  idle_timeout       = 60
  tags = local.tags
}

resource "aws_lb_target_group" "accounts" {
  name        = "${var.project}-tg-acc"
  port        = 8000
  protocol    = "HTTP"
  vpc_id      = module.vpc.vpc_id
  target_type = "ip"
  health_check {{ path = "/healthz" matcher = "200-399" port = "8000" }}
}

resource "aws_lb_target_group" "payments" {
  name        = "${var.project}-tg-pay"
  port        = 8000
  protocol    = "HTTP"
  vpc_id      = module.vpc.vpc_id
  target_type = "ip"
  health_check {{ path = "/healthz" matcher = "200-399" port = "8000" }}
}

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.app.arn
  port = 80
  protocol = "HTTP"
  default_action {{ type = "fixed-response" fixed_response {{ content_type = "text/plain" message_body = "OK" status_code = "200" }} }}
}

resource "aws_lb_listener_rule" "acc" {
  listener_arn = aws_lb_listener.http.arn
  priority     = 10
  action {{ type = "forward" target_group_arn = aws_lb_target_group.accounts.arn }}
  condition {{ path_pattern {{ values = ["/accounts*", "/accounts/*"] }} }}
}

resource "aws_lb_listener_rule" "pay" {
  listener_arn = aws_lb_listener.http.arn
  priority     = 20
  action {{ type = "forward" target_group_arn = aws_lb_target_group.payments.arn }}
  condition {{ path_pattern {{ values = ["/payments*", "/payments/*"] }} }}
}

# Accounts task/service
resource "aws_ecs_task_definition" "accounts" {
  family                   = "${var.project}-accounts"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = "256"
  memory                   = "512"
  execution_role_arn       = aws_iam_role.task_exec.arn
  container_definitions = jsonencode([{
    name      = "accounts"
    image     = "${aws_ecr_repository.svc["accounts"].repository_url}:latest"
    essential = true
    portMappings = [{{ containerPort = 8000, protocol = "tcp" }}]
    logConfiguration = { logDriver = "awslogs", options = { awslogs-region = var.aws_region, awslogs-group = "/ecs/${var.project}/accounts", awslogs-stream-prefix = "ecs" } }
    environment = [
      {{ name = "SERVICE_NAME", value = "accounts" }}
    ]
  }])
  runtime_platform {{ operating_system_family = "LINUX" cpu_architecture = "X86_64" }}
}

resource "aws_cloudwatch_log_group" "acc" {
  name = "/ecs/${var.project}/accounts"
  retention_in_days = 14
}

resource "aws_ecs_service" "accounts" {
  name            = "${var.project}-acc-svc"
  cluster         = aws_ecs_cluster.this.id
  task_definition = aws_ecs_task_definition.accounts.arn
  desired_count   = 1
  launch_type     = "FARGATE"
  network_configuration { subnets = module.vpc.private_subnets security_groups = [aws_security_group.svc.id] assign_public_ip = false }
  load_balancer {{ target_group_arn = aws_lb_target_group.accounts.arn container_name = "accounts" container_port = 8000 }}
  depends_on = [aws_lb_listener.http]
}

# Payments task/service
resource "aws_ecs_task_definition" "payments" {
  family                   = "${var.project}-payments"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = "256"
  memory                   = "512"
  execution_role_arn       = aws_iam_role.task_exec.arn
  container_definitions = jsonencode([{
    name      = "payments"
    image     = "${aws_ecr_repository.svc["payments"].repository_url}:latest"
    essential = true
    portMappings = [{{ containerPort = 8000, protocol = "tcp" }}]
    logConfiguration = { logDriver = "awslogs", options = { awslogs-region = var.aws_region, awslogs-group = "/ecs/${var.project}/payments", awslogs-stream-prefix = "ecs" } }
    environment = [
      {{ name = "SERVICE_NAME", value = "payments" }}
    ]
  }])
  runtime_platform {{ operating_system_family = "LINUX" cpu_architecture = "X86_64" }}
}

resource "aws_cloudwatch_log_group" "pay" {
  name = "/ecs/${var.project}/payments"
  retention_in_days = 14
}

resource "aws_ecs_service" "payments" {
  name            = "${var.project}-pay-svc"
  cluster         = aws_ecs_cluster.this.id
  task_definition = aws_ecs_task_definition.payments.arn
  desired_count   = 1
  launch_type     = "FARGATE"
  network_configuration { subnets = module.vpc.private_subnets security_groups = [aws_security_group.svc.id] assign_public_ip = false }
  load_balancer {{ target_group_arn = aws_lb_target_group.payments.arn container_name = "payments" container_port = 8000 }}
  depends_on = [aws_lb_listener.http]
}
