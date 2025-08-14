# Core Variables
variable "aws_region" {
  description = "AWS Region to deploy resources"
  type        = string
  default     = "us-east-1"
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
  default     = "rag-pipeline"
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
  default     = ["10.0.1.0/24", "10.0.2.0/24"]
}

variable "availability_zones" {
  description = "List of availability zones"
  type        = list(string)
  default     = ["us-east-1a", "us-east-1b"]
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

# SQS Variables
variable "sqs_message_retention_seconds" {
  description = "Message retention period for SQS queues"
  type        = number
  default     = 345600 # 4 days
}

variable "sqs_visibility_timeout_seconds" {
  description = "Visibility timeout for SQS queues"
  type        = number
  default     = 300
}

variable "enable_sqs_dlq" {
  description = "Enable Dead Letter Queue for SQS queues"
  type        = bool
  default     = true
}

# S3 Variables
variable "s3_versioning" {
  description = "Enable versioning for S3 bucket"
  type        = bool
  default     = true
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

variable "dynamodb_point_in_time_recovery" {
  description = "Enable point-in-time recovery for DynamoDB"
  type        = bool
  default     = true
}

# Security Variables
variable "enable_encryption" {
  description = "Enable KMS encryption for resources"
  type        = bool
  default     = true
}

variable "tags" {
  description = "Common tags for all resources"
  type        = map(string)
  default = {
    Terraform   = "true"
    Environment = "dev"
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
  description = "VPC endpoint type (Interface/Gateway)"
  type        = string
  default     = "Interface"
}

# Security Group Variables
variable "vpc_endpoint_sg_ingress_cidr" {
  description = "CIDR blocks for VPC endpoint security group ingress"
  type        = list(string)
  default     = ["10.0.0.0/16"]
}

variable "lambda_sg_egress_cidr" {
  description = "CIDR blocks for Lambda security group egress"
  type        = list(string)
  default     = ["0.0.0.0/0"]
}