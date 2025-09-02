resource "random_password" "db" {
  length  = 20
  special = true
}

resource "aws_secretsmanager_secret" "db" {
  name = "${var.project}/db-creds"
}

resource "aws_secretsmanager_secret_version" "db" {
  secret_id     = aws_secretsmanager_secret.db.id
  secret_string = jsonencode({
    username = var.db_username,
    password = random_password.db.result,
    engine   = "aurora-postgresql"
  })
}

module "aurora" {
  source  = "terraform-aws-modules/rds-aurora/aws"
  version = "~> 9.0"

  name                     = "${var.project}-aurora"
  engine                   = "aurora-postgresql"
  engine_version           = "15.4"
  instance_class           = "db.serverless"
  serverlessv2_scaling_configuration = { min_capacity = 0.5, max_capacity = 2.0 }

  vpc_id                   = module.vpc.vpc_id
  subnets                  = module.vpc.private_subnets
  create_db_subnet_group   = true

  apply_immediately        = true
  monitoring_interval      = 0

  database_name            = var.db_name
  master_username          = var.db_username
  master_password          = random_password.db.result

  security_group_rules = [{
    type                     = "ingress"
    from_port                = 5432
    to_port                  = 5432
    protocol                 = "tcp"
    source_security_group_id = aws_security_group.svc.id
  }]

  tags = local.tags
}
