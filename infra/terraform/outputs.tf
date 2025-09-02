output "alb_dns" { value = aws_lb.app.dns_name }
output "ecr_repos" { value = {{ for k, v in aws_ecr_repository.svc : k => v.repository_url }} }
