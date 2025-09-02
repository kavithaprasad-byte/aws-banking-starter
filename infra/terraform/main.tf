terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  backend "s3" {
    # TODO: fill in your remote state bucket/table or switch to local for first run
    # bucket = "your-tf-state-bucket"
    # key    = "banking/infra.tfstate"
    # region = "us-east-1"
    # dynamodb_table = "your-tf-locks"
  }
}

provider "aws" {
  region = var.aws_region
}

locals {
  project = var.project
  tags = { Project = var.project }
}
