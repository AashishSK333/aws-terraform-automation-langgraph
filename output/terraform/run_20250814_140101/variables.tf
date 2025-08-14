# Core Variables
variable "aws_region" {
  description = "AWS region to deploy resources"
  type        = string
  default     = "us-west-2"
}

variable "environment" {
  description = "Environment name (dev/staging/prod)"
  type        = string
  default     = "dev"
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be one of: dev, staging, prod"
  }
}

variable "project_name" {
  description = "Name of the project/application"
  type        = string
  default     = "rag-generation"
}

# Network Variables
variable "vpc_cidr" {
  description = "CIDR block for VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "private_subnet_cidrs" {
  description = "CIDR blocks for private subnets"
  type        = list(string)
  default     = ["10.0.1.0/24"]
}

# Lambda Variables
variable "lambda_runtime" {
  description = "Runtime for Lambda functions"
  type        = string
  default     = "python3.9"
}

variable "lambda_memory_size" {
  description = "Memory allocation for Lambda functions (MB)"
  type        = map(number)
  default = {
    "data-ingestion-service" = 256
    "data-extract-service"   = 512
    "data-chunk-service"     = 512
  }
}

variable "lambda_timeout" {
  description = "Timeout for Lambda functions (seconds)"
  type        = map(number)
  default = {
    "data-ingestion-service" = 30
    "data-extract-service"   = 60
    "data-chunk-service"     = 60
  }
}

# S3 Variables
variable "s3_bucket_name" {
  description = "Name of the S3 bucket for data storage"
  type        = string
  default     = null # Will be constructed using project_name and environment
}

variable "s3_force_destroy" {
  description = "Allow force destroy of S3 bucket"
  type        = bool
  default     = false
}

# DynamoDB Variables
variable "dynamodb_billing_mode" {
  description = "DynamoDB billing mode"
  type        = string
  default     = "PAY_PER_REQUEST"
}

variable "dynamodb_table_name" {
  description = "Name of the DynamoDB table"
  type        = string
  default     = "data-chunk-db"
}

# SQS Variables
variable "sqs_message_retention_seconds" {
  description = "Message retention period for SQS queues"
  type        = number
  default     = 345600 # 4 days
}

variable "sqs_visibility_timeout_seconds" {
  description = "Visibility timeout for SQS queues"
  type        = number
  default     = 300 # 5 minutes
}

variable "enable_sqs_dlq" {
  description = "Enable Dead Letter Queue for SQS queues"
  type        = bool
  default     = true
}

variable "sqs_max_receive_count" {
  description = "Maximum number of times a message can be received before moving to DLQ"
  type        = number
  default     = 3
}

# Security Variables
variable "enable_encryption" {
  description = "Enable encryption for supported services"
  type        = bool
  default     = true
}

variable "kms_deletion_window" {
  description = "Waiting period for KMS key deletion"
  type        = number
  default     = 7
}

# Tags
variable "tags" {
  description = "Common tags for all resources"
  type        = map(string)
  default = {
    Terraform = "true"
  }
}

# EventBridge Variables
variable "eventbridge_schedule_expression" {
  description = "Schedule expression for EventBridge rule"
  type        = string
  default     = "rate(1 hour)"
}

# VPC Endpoint Variables
variable "enable_vpc_endpoints" {
  description = "Enable VPC endpoints for AWS services"
  type        = bool
  default     = true
}

variable "vpc_endpoint_type" {
  description = "Type of VPC endpoint (Interface or Gateway)"
  type        = map(string)
  default = {
    "s3"        = "Gateway"
    "dynamodb"  = "Gateway"
    "sqs"       = "Interface"
  }
}