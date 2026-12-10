variable "region" {
  type    = string
  default = "us-east-1"
}

variable "env" {
  type        = string
  description = "Environment name, e.g. staging or production."
}

variable "vpc_id" {
  type = string
}

variable "public_subnet_ids" {
  type        = list(string)
  description = "Subnets for the load balancer."
}

variable "private_subnet_ids" {
  type        = list(string)
  description = "Subnets for ECS tasks, RDS and ElastiCache."
}

variable "certificate_arn" {
  type        = string
  description = "ACM certificate for the HTTPS listener."
}

variable "image" {
  type        = string
  description = "Full image reference, e.g. 123456789012.dkr.ecr.us-east-1.amazonaws.com/procure:<sha>."
}

variable "app_secrets_arn" {
  type        = string
  description = "Secrets Manager secret (JSON) with DJANGO_SECRET_KEY, ACCOUNTING_API_KEY, ACCOUNTING_WEBHOOK_SECRET, OIDC_RP_CLIENT_SECRET, DATABASE_URL."
}

variable "web_count" {
  type    = number
  default = 2
}

variable "worker_count" {
  type    = number
  default = 2
}

variable "db_instance_class" {
  type    = string
  default = "db.t4g.medium"
}

variable "cache_node_type" {
  type    = string
  default = "cache.t4g.small"
}
