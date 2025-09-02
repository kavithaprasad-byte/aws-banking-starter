resource "aws_ecr_repository" "svc" {
  for_each = toset(var.ecr_repos)
  name                 = "${var.project}-${each.value}"
  image_tag_mutability = "MUTABLE"
  image_scanning_configuration { scan_on_push = true }
  tags = local.tags
}
