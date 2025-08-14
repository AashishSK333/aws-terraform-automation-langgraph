terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  required_version = ">= 1.0"
}

provider "aws" {
  region = var.region
}

# Variables
variable "region" {
  type = string
}

variable "environment" {
  type = string
}

variable "project_name" {
  type = string
}

locals {
  common_tags = {
    Environment = var.environment
    Project     = var.project_name
    ManagedBy   = "Terraform"
  }
}

# VPC and Networking
resource "aws_vpc" "main" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = merge(local.common_tags, {
    Name = "${var.project_name}-vpc"
  })
}

resource "aws_subnet" "private" {
  vpc_id            = aws_vpc.main.id
  cidr_block        = "10.0.1.0/24"
  availability_zone = "${var.region}a"

  tags = merge(local.common_tags, {
    Name = "${var.project_name}-private-subnet"
  })
}

# Security Groups
resource "aws_security_group" "lambda" {
  name        = "${var.project_name}-lambda-sg"
  description = "Security group for Lambda functions"
  vpc_id      = aws_vpc.main.id

  egress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = merge(local.common_tags, {
    Name = "${var.project_name}-lambda-sg"
  })
}

resource "aws_security_group" "vpc_endpoints" {
  name        = "${var.project_name}-endpoint-sg"
  description = "Security group for VPC endpoints"
  vpc_id      = aws_vpc.main.id

  ingress {
    from_port       = 443
    to_port         = 443
    protocol        = "tcp"
    security_groups = [aws_security_group.lambda.id]
  }

  tags = merge(local.common_tags, {
    Name = "${var.project_name}-endpoint-sg"
  })
}

# VPC Endpoints
resource "aws_vpc_endpoint" "s3" {
  vpc_id       = aws_vpc.main.id
  service_name = "com.amazonaws.${var.region}.s3"
  vpc_endpoint_type = "Gateway"
  route_table_ids = [aws_route_table.private.id]

  tags = merge(local.common_tags, {
    Name = "${var.project_name}-s3-endpoint"
  })
}

resource "aws_vpc_endpoint" "dynamodb" {
  vpc_id       = aws_vpc.main.id
  service_name = "com.amazonaws.${var.region}.dynamodb"
  vpc_endpoint_type = "Gateway"
  route_table_ids = [aws_route_table.private.id]

  tags = merge(local.common_tags, {
    Name = "${var.project_name}-dynamodb-endpoint"
  })
}

resource "aws_vpc_endpoint" "sqs" {
  vpc_id             = aws_vpc.main.id
  service_name       = "com.amazonaws.${var.region}.sqs"
  vpc_endpoint_type  = "Interface"
  subnet_ids         = [aws_subnet.private.id]
  security_group_ids = [aws_security_group.vpc_endpoints.id]

  private_dns_enabled = true

  tags = merge(local.common_tags, {
    Name = "${var.project_name}-sqs-endpoint"
  })
}

# Route Table
resource "aws_route_table" "private" {
  vpc_id = aws_vpc.main.id

  tags = merge(local.common_tags, {
    Name = "${var.project_name}-private-rt"
  })
}

resource "aws_route_table_association" "private" {
  subnet_id      = aws_subnet.private.id
  route_table_id = aws_route_table.private.id
}

# S3 Bucket
resource "aws_s3_bucket" "extract_data_store" {
  bucket = "${var.project_name}-extract-data-store"

  tags = local.common_tags
}

resource "aws_s3_bucket_server_side_encryption_configuration" "extract_data_store" {
  bucket = aws_s3_bucket.extract_data_store.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# DynamoDB Table
resource "aws_dynamodb_table" "data_chunk" {
  name           = "${var.project_name}-data-chunk"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "id"
  stream_enabled = true

  attribute {
    name = "id"
    type = "S"
  }

  server_side_encryption {
    enabled = true
  }

  tags = local.common_tags
}

# SQS Queues
resource "aws_sqs_queue" "new_ingestion" {
  name = "${var.project_name}-new-ingestion"
  
  visibility_timeout_seconds = 300
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.new_ingestion_dlq.arn
    maxReceiveCount     = 3
  })

  tags = local.common_tags
}

resource "aws_sqs_queue" "new_ingestion_dlq" {
  name = "${var.project_name}-new-ingestion-dlq"
  
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true

  tags = local.common_tags
}

resource "aws_sqs_queue" "new_chunk" {
  name = "${var.project_name}-new-chunk"
  
  visibility_timeout_seconds = 300
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.new_chunk_dlq.arn
    maxReceiveCount     = 3
  })

  tags = local.common_tags
}

resource "aws_sqs_queue" "new_chunk_dlq" {
  name = "${var.project_name}-new-chunk-dlq"
  
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true

  tags = local.common_tags
}

# EventBridge Rule
resource "aws_cloudwatch_event_rule" "rag_generation" {
  name                = "${var.project_name}-rag-generation"
  description         = "Triggers the data ingestion workflow"
  schedule_expression = "rate(1 hour)"

  tags = local.common_tags
}

resource "aws_cloudwatch_event_target" "lambda_target" {
  rule      = aws_cloudwatch_event_rule.rag_generation.name
  target_id = "SendToLambda"
  arn       = aws_lambda_function.data_ingestion.arn
}

# Lambda Functions
resource "aws_lambda_function" "data_ingestion" {
  filename         = "data_ingestion.zip"
  function_name    = "${var.project_name}-data-ingestion"
  role            = aws_iam_role.lambda_ingestion.arn
  handler         = "index.handler"
  runtime         = "nodejs18.x"
  timeout         = 300
  memory_size     = 256

  vpc_config {
    subnet_ids         = [aws_subnet.private.id]
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = {
      SQS_QUEUE_URL = aws_sqs_queue.new_ingestion.url
    }
  }

  tags = local.common_tags
}

resource "aws_lambda_function" "data_extract" {
  filename         = "data_extract.zip"
  function_name    = "${var.project_name}-data-extract"
  role            = aws_iam_role.lambda_extract.arn
  handler         = "index.handler"
  runtime         = "nodejs18.x"
  timeout         = 300
  memory_size     = 256

  vpc_config {
    subnet_ids         = [aws_subnet.private.id]
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = {
      S3_BUCKET     = aws_s3_bucket.extract_data_store.id
      SQS_QUEUE_URL = aws_sqs_queue.new_chunk.url
    }
  }

  tags = local.common_tags
}

resource "aws_lambda_function" "data_chunk" {
  filename         = "data_chunk.zip"
  function_name    = "${var.project_name}-data-chunk"
  role            = aws_iam_role.lambda_chunk.arn
  handler         = "index.handler"
  runtime         = "nodejs18.x"
  timeout         = 300
  memory_size     = 256

  vpc_config {
    subnet_ids         = [aws_subnet.private.id]
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = {
      S3_BUCKET      = aws_s3_bucket.extract_data_store.id
      DYNAMODB_TABLE = aws_dynamodb_table.data_chunk.name
    }
  }

  tags = local.common_tags
}

# Lambda Event Source Mappings
resource "aws_lambda_event_source_mapping" "extract_trigger" {
  event_source_arn = aws_sqs_queue.new_ingestion.arn
  function_name    = aws_lambda_function.data_extract.arn
  batch_size       = 1
}

resource "aws_lambda_event_source_mapping" "chunk_trigger" {
  event_source_arn = aws_sqs_queue.new_chunk.arn
  function_name    = aws_lambda_function.data_chunk.arn
  batch_size       = 1
}

# IAM Roles and Policies
resource "aws_iam_role" "lambda_ingestion" {
  name = "${var.project_name}-lambda-ingestion-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = local.common_tags
}

resource "aws_iam_role" "lambda_extract" {
  name = "${var.project_name}-lambda-extract-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = local.common_tags
}

resource "aws_iam_role" "lambda_chunk" {
  name = "${var.project_name}-lambda-chunk-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = local.common_tags
}

# Attach necessary IAM policies (simplified for brevity - in production, create more granular policies)
resource "aws_iam_role_policy_attachment" "lambda_basic" {
  for_each = toset([
    aws_iam_role.lambda_ingestion.name,
    aws_iam_role.lambda_extract.name,
    aws_iam_role.lambda_chunk.name
  ])
  
  role       = each.value
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}