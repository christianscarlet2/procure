terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  # Configure a remote backend (S3 + DynamoDB lock) per environment before the first apply.
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { app = "procure", env = var.env }
  }
}
