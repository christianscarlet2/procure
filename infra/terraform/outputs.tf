output "alb_dns_name" {
  value = aws_lb.web.dns_name
}

output "migrate_task_definition" {
  value       = aws_ecs_task_definition.role["migrate"].arn
  description = "Run once per deploy, before updating the web service."
}

output "db_endpoint" {
  value = aws_db_instance.postgres.address
}

output "redis_endpoint" {
  value = aws_elasticache_replication_group.redis.primary_endpoint_address
}
