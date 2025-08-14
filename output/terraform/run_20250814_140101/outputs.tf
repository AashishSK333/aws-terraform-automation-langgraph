# VPC and Network Outputs
output "vpc_id" {
  description = "ID of the VPC"
  value       = aws_vpc.main.id
}

output "private_subnet_ids" {
  description = "IDs of private subnets"
  value       = aws_subnet.private[*].id
}

# Security Group Outputs
output "lambda_security_group_id" {
  description = "ID of the security group used by Lambda functions"
  value       = aws_security_group.lambda.id
}

output "endpoint_security_group_id" {
  description = "ID of the security group used by VPC endpoints"
  value       = aws_security_group.endpoints.id
}

# Lambda Function Outputs
output "ingestion_lambda_arn" {
  description = "ARN of the data ingestion Lambda function"
  value       = aws_lambda_function.data_ingestion_service.arn
}

output "extract_lambda_arn" {
  description = "ARN of the data extraction Lambda function"
  value       = aws_lambda_function.data_extract_service.arn
}

output "chunk_lambda_arn" {
  description = "ARN of the data chunking Lambda function"
  value       = aws_lambda_function.data_chunk_service.arn
}

# SQS Queue Outputs
output "ingestion_queue_url" {
  description = "URL of the new ingestion SQS queue"
  value       = aws_sqs_queue.new_ingestion_sqs.url
}

output "ingestion_queue_arn" {
  description = "ARN of the new ingestion SQS queue"
  value       = aws_sqs_queue.new_ingestion_sqs.arn
}

output "chunk_queue_url" {
  description = "URL of the new chunk SQS queue"
  value       = aws_sqs_queue.new_chunk_sqs.url
}

output "chunk_queue_arn" {
  description = "ARN of the new chunk SQS queue"
  value       = aws_sqs_queue.new_chunk_sqs.arn
}

# S3 Bucket Outputs
output "extract_data_bucket_id" {
  description = "ID of the S3 bucket storing extracted data"
  value       = aws_s3_bucket.extract_data_store.id
}

output "extract_data_bucket_arn" {
  description = "ARN of the S3 bucket storing extracted data"
  value       = aws_s3_bucket.extract_data_store.arn
}

# DynamoDB Outputs
output "chunk_table_id" {
  description = "ID of the DynamoDB table storing chunk metadata"
  value       = aws_dynamodb_table.data_chunk_db.id
}

output "chunk_table_arn" {
  description = "ARN of the DynamoDB table storing chunk metadata"
  value       = aws_dynamodb_table.data_chunk_db.arn
}

# VPC Endpoint Outputs
output "s3_vpc_endpoint_id" {
  description = "ID of the S3 VPC Gateway Endpoint"
  value       = aws_vpc_endpoint.s3.id
}

output "dynamodb_vpc_endpoint_id" {
  description = "ID of the DynamoDB VPC Gateway Endpoint"
  value       = aws_vpc_endpoint.dynamodb.id
}

output "sqs_vpc_endpoint_id" {
  description = "ID of the SQS VPC Interface Endpoint"
  value       = aws_vpc_endpoint.sqs.id
}

# EventBridge Rule Output
output "eventbridge_rule_arn" {
  description = "ARN of the EventBridge rule triggering the ingestion workflow"
  value       = aws_cloudwatch_event_rule.rag_generation.arn
}

# IAM Role Outputs
output "lambda_role_arns" {
  description = "ARNs of the IAM roles used by Lambda functions"
  value = {
    ingestion = aws_iam_role.lambda_ingestion_role.arn
    extract   = aws_iam_role.lambda_extract_role.arn
    chunk     = aws_iam_role.lambda_chunk_role.arn
  }
}