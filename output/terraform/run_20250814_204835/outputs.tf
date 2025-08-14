# VPC and Network Outputs
output "vpc_id" {
  description = "ID of the VPC"
  value       = aws_vpc.main.id
}

output "private_subnet_ids" {
  description = "IDs of private subnets"
  value       = aws_subnet.private[*].id
}

output "vpc_endpoint_ids" {
  description = "IDs of VPC Endpoints"
  value = {
    s3        = aws_vpc_endpoint.s3.id
    dynamodb  = aws_vpc_endpoint.dynamodb.id
    sqs       = aws_vpc_endpoint.sqs.id
  }
}

# Security Group Outputs
output "lambda_security_group_id" {
  description = "ID of security group attached to Lambda functions"
  value       = aws_security_group.lambda.id
}

output "endpoint_security_group_id" {
  description = "ID of security group for VPC endpoints"
  value       = aws_security_group.endpoints.id
}

# Lambda Function Outputs
output "lambda_function_arns" {
  description = "ARNs of Lambda functions"
  value = {
    ingestion = aws_lambda_function.data_ingestion_service.arn
    extract   = aws_lambda_function.data_extract_service.arn
    chunk     = aws_lambda_function.data_chunk_service.arn
  }
}

output "lambda_function_names" {
  description = "Names of Lambda functions"
  value = {
    ingestion = aws_lambda_function.data_ingestion_service.function_name
    extract   = aws_lambda_function.data_extract_service.function_name
    chunk     = aws_lambda_function.data_chunk_service.function_name
  }
}

# SQS Queue Outputs
output "sqs_queue_arns" {
  description = "ARNs of SQS queues"
  value = {
    ingestion = aws_sqs_queue.new_ingestion_sqs.arn
    chunk     = aws_sqs_queue.new_chunk_sqs.arn
  }
}

output "sqs_queue_urls" {
  description = "URLs of SQS queues"
  value = {
    ingestion = aws_sqs_queue.new_ingestion_sqs.url
    chunk     = aws_sqs_queue.new_chunk_sqs.url
  }
}

# DynamoDB Outputs
output "dynamodb_table_arn" {
  description = "ARN of DynamoDB table"
  value       = aws_dynamodb_table.data_chunk_db.arn
}

output "dynamodb_table_id" {
  description = "Name/ID of DynamoDB table"
  value       = aws_dynamodb_table.data_chunk_db.id
}

# S3 Bucket Outputs
output "s3_bucket_arn" {
  description = "ARN of S3 bucket"
  value       = aws_s3_bucket.extract_data_store.arn
}

output "s3_bucket_id" {
  description = "Name/ID of S3 bucket"
  value       = aws_s3_bucket.extract_data_store.id
}

# EventBridge Outputs
output "eventbridge_rule_arn" {
  description = "ARN of EventBridge rule"
  value       = aws_cloudwatch_event_rule.rag_generation.arn
}

# IAM Role Outputs
output "lambda_role_arns" {
  description = "ARNs of IAM roles attached to Lambda functions"
  value = {
    ingestion = aws_iam_role.lambda_ingestion_role.arn
    extract   = aws_iam_role.lambda_extract_role.arn
    chunk     = aws_iam_role.lambda_chunk_role.arn
  }
}

# KMS Key Outputs
output "kms_key_arn" {
  description = "ARN of KMS key used for encryption"
  value       = aws_kms_key.main.arn
}

# Dead Letter Queue Outputs
output "dlq_queue_arns" {
  description = "ARNs of Dead Letter Queues"
  value = {
    ingestion = aws_sqs_queue.ingestion_dlq.arn
    chunk     = aws_sqs_queue.chunk_dlq.arn
  }
}