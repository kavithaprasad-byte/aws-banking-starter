variable "project" { type = string default = "banking-app" }
variable "aws_region" { type = string default = "us-east-1" }
variable "vpc_cidr"   { type = string default = "10.20.0.0/16" }
variable "public_subnets"  { type = list(string) default = ["10.20.0.0/24","10.20.1.0/24"] }
variable "private_subnets" { type = list(string) default = ["10.20.10.0/24","10.20.11.0/24"] }

variable "db_username" { type = string default = "bank" }
variable "db_name"     { type = string default = "bankdb" }
variable "ecr_repos"   { type = list(string) default = ["accounts","payments"] }
