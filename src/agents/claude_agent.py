"""
Claude agent for Terraform code generation (modular, JSON-first).

Generates a modular set of Terraform files from architecture_analysis JSON.
Guarantees non-empty, meaningful required files via:
1. JSON schema enforcement for model output
2. Legacy <file path="..."> fallback
3. Rich deterministic skeletons (NOT just comments)
4. Post-generation quality enforcement (replacing weak content)

No disk writes here: workflow TerraformWriter persists results.
"""
from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Tuple

from anthropic import AsyncAnthropic

from src.agents.base_agent import BaseAgent
from src.graph.state import AgentType

logger = logging.getLogger(__name__)


class ClaudeAgent(BaseAgent):
    CORE_REQUIRED_FILES = [
        "providers.tf",
        "variables.tf",
        "network.tf",
        "security.tf",
        "compute.tf",
        "storage.tf",
        "databases.tf",
        "outputs.tf",
        "main.tf",
    ]

    OPTIONAL_CATEGORY_FILES = [
        "lambda.tf",
        "containers.tf",
        "messaging.tf",
        "analytics.tf",
        "monitoring.tf",
    ]

    def __init__(self, api_key: str, model_name: str = "claude-4-sonnet"):
        super().__init__(AgentType.CLAUDE, api_key, model_name)
        self.client = AsyncAnthropic(api_key=api_key)
        self.output_dir = Path("output/terraform")
        self.min_meaningful_lines = int(os.environ.get("A2A_MIN_MEANINGFUL_LINES", "3"))

    # ---------------- BaseAgent required interface ----------------

    def _validate_input(self, input_data: Dict[str, Any]) -> None:
        if "architecture_analysis" not in input_data:
            raise ValueError("Missing 'architecture_analysis' for Terraform generation")

    async def _process(self, input_data: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        arch = input_data["architecture_analysis"]
        required_files = list(self.CORE_REQUIRED_FILES)

        prompt = self._build_prompt(arch, required_files)
        raw_text = await self._invoke_model(prompt)
        terraform_files, model_metadata, parse_mode = self._extract_files_from_response(raw_text)

        if not terraform_files:
            logger.warning("Primary JSON parsing failed; attempting legacy <file> tag parsing.")
            # FIX: Properly handle tuple unpacking
            terraform_files, _ = self._legacy_file_tag_parse(raw_text)
            parse_mode = "legacy_file_tags"

        if not terraform_files:
            logger.error("All parsing attempts failed. Using rich deterministic skeleton set.")
            terraform_files = self._fallback_rich_skeleton(arch)
            parse_mode = "rich_skeleton_fallback"

        # Ensure all required file names exist
        missing_names = [f for f in required_files if f not in terraform_files]
        if missing_names:
            logger.warning(f"Missing required files: {missing_names}. Adding rich skeletons.")
            for f in missing_names:
                terraform_files[f] = self._rich_skeleton_content(f, arch)

        # Replace weak/empty required files
        empty_replaced, weak_replaced = self._enforce_required_file_quality(terraform_files, arch)

        # Duplicate detection
        duplicate_warnings, logical_dup_warnings = self._detect_duplicates(terraform_files)

        # Outputs augmentation
        terraform_files["outputs.tf"] = self._ensure_outputs(terraform_files.get("outputs.tf", ""), terraform_files)

        # Normalize content
        terraform_files = {fname: self._normalize_content(content) for fname, content in terraform_files.items()}

        generation_metadata = {
            "parse_mode": parse_mode,
            "files_generated": list(terraform_files.keys()),
            "file_count": len(terraform_files),
            "missing_required_files_added": missing_names,
            "empty_required_files_replaced": empty_replaced,
            "weak_required_files_replaced": weak_replaced,
            "duplicate_warnings": duplicate_warnings + logical_dup_warnings,
            "architecture_summary_keys": list(arch.keys()),
            "model_raw_bytes": len(raw_text.encode("utf-8")) if raw_text else 0,
            "model_metadata": model_metadata,
            "min_meaningful_lines_threshold": self.min_meaningful_lines,
        }

        # Log quick summary
        logger.info(
            "Claude generation summary: mode=%s required=%d files=%d replaced_empty=%s replaced_weak=%s duplicates=%d",
            parse_mode,
            len(self.CORE_REQUIRED_FILES),
            len(terraform_files),
            empty_replaced,
            weak_replaced,
            len(generation_metadata["duplicate_warnings"]),
        )

        return {
            "terraform_code": terraform_files,
            "generation_metadata": generation_metadata
        }

    # ---------------- Prompt construction & model call ----------------

    def _build_prompt(self, architecture: Dict[str, Any], required_files: List[str]) -> str:
        architecture_json = json.dumps(architecture, indent=2)
        required_list_str = "\n".join(f"- {f}" for f in required_files)
        optional_list_str = "\n".join(f"- {f}" for f in self.OPTIONAL_CATEGORY_FILES)
        return f"""
You are a senior AWS Terraform engineer. Produce MODULAR Terraform.

STRICT OUTPUT FORMAT:
Return ONLY a single JSON object (no markdown fences) with keys:
  terraform_files -> object (filename => Terraform code string)
  metadata -> object with: required_files_present, optional_files_present, warnings, notes

REQUIRED FILES (must be meaningful, non-empty — real resources / variables):
{required_list_str}

OPTIONAL FILES (include ONLY if relevant):
{optional_list_str}

EXPECTATIONS:
- providers.tf: terraform + aws provider (region from variable)
- variables.tf: region, environment, project, vpc_cidr, public_subnet_cidrs, private_subnet_cidrs, instance_type, tags
- network.tf: VPC, subnets (public/private), IGW, route table, associations
- security.tf: security groups (web/app/db if needed) with ingress/egress
- compute.tf: EC2 instances (web/app tiers) or ASG; use data.aws_ami
- storage.tf: S3 bucket + DynamoDB table (if architecture implies state / data)
- databases.tf: ONLY relational/RDS resources (omit if none)
- outputs.tf: vpc id, subnet ids, instance ids + public IPs, sg ids, bucket, dynamodb table
- main.tf: locals (common_tags), data sources, shared references
- Tag resources: Name, Environment, Project, ManagedBy="A2A"
- NO duplicate resource type+name across files
- Use variables (no hard-coded region/CIDRs/instance types)
- Use snake_case names

INPUT_ARCHITECTURE_JSON:
{architecture_json}

Return ONLY JSON:
{{
  "terraform_files": {{
    "providers.tf": "terraform {{ ... }}\\nprovider \\"aws\\" {{ ... }}",
    "variables.tf": "variable \\"aws_region\\" {{ ... }}",
    "network.tf": "resource \\"aws_vpc\\" \\"main\\" {{ ... }}",
    "security.tf": "resource \\"aws_security_group\\" \\"web\\" {{ ... }}",
    "compute.tf": "resource \\"aws_instance\\" \\"web\\" {{ ... }}",
    "storage.tf": "resource \\"aws_s3_bucket\\" \\"static\\" {{ ... }}",
    "databases.tf": "# (Empty if no relational DB)",
    "outputs.tf": "output \\"vpc_id\\" {{ ... }}",
    "main.tf": "locals {{ ... }}"
  }},
  "metadata": {{
    "required_files_present": [],
    "optional_files_present": [],
    "warnings": [],
    "notes": ""
  }}
}}
"""

    async def _invoke_model(self, prompt: str) -> str:
        response = await self.client.messages.create(
            model=self.model_name,
            max_tokens=6000,
            temperature=0.12,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text if response.content else ""

    # ---------------- Parsing ----------------

    def _extract_files_from_response(
        self, text: str
    ) -> Tuple[Dict[str, str], Dict[str, Any], str]:
        if not text:
            return {}, {}, "empty_response"
        json_candidate = self._extract_first_json_object(text)
        if not json_candidate:
            return {}, {}, "no_json_detected"
        try:
            data = json.loads(json_candidate)
        except json.JSONDecodeError as e:
            logger.debug("JSON decode error: %s", e)
            return {}, {}, "json_decode_error"
        tf_files = data.get("terraform_files")
        if not isinstance(tf_files, dict):
            return {}, {}, "no_terraform_files_key"
        metadata = data.get("metadata", {})
        return tf_files, metadata, "json_success"

    def _extract_first_json_object(self, text: str) -> str | None:
        start = text.find("{")
        if start == -1:
            return None
        depth = 0
        in_string = False
        escape = False
        for i in range(start, len(text)):
            ch = text[i]
            if in_string:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_string = False
            else:
                if ch == '"':
                    in_string = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        return text[start:i+1]
        return None

    def _legacy_file_tag_parse(self, text: str) -> Tuple[Dict[str, str], str]:
        files: Dict[str, str] = {}
        pattern = re.compile(r'<file path="([^"]+)">\s*(.*?)\s*</file>', re.DOTALL)
        for m in pattern.finditer(text):
            fn = m.group(1).strip()
            content = self._strip_markdown_fences(m.group(2))
            if fn:
                files[fn] = content
        return files, "legacy_file_tags" if files else ("", "legacy_empty")

    # ---------------- Quality enforcement ----------------

    def _enforce_required_file_quality(
        self, terraform_files: Dict[str, str], arch: Dict[str, Any]
    ) -> Tuple[List[str], List[str]]:
        empty_replaced: List[str] = []
        weak_replaced: List[str] = []
        for fname in self.CORE_REQUIRED_FILES:
            if fname not in terraform_files:
                continue
            content = terraform_files[fname]
            if not content or not content.strip():
                terraform_files[fname] = self._rich_skeleton_content(fname, arch)
                empty_replaced.append(fname)
                continue
            if self._is_weak_content(content):
                if not self._has_semantic_blocks(content):
                    terraform_files[fname] = self._rich_skeleton_content(fname, arch)
                    weak_replaced.append(fname)
        if empty_replaced or weak_replaced:
            logger.info(
                "Replaced weak content: empty=%s weak=%s",
                empty_replaced, weak_replaced
            )
        return empty_replaced, weak_replaced

    def _is_weak_content(self, content: str) -> bool:
        lines = [l for l in content.splitlines() if l.strip()]
        non_comment = [l for l in lines if not l.strip().startswith("#") and not l.strip().startswith("//")]
        return len(non_comment) < self.min_meaningful_lines

    def _has_semantic_blocks(self, content: str) -> bool:
        return bool(re.search(r'\b(resource|variable|output|provider|data|locals|module)\b', content))

    # ---------------- Duplicate detection ----------------

    def _detect_duplicates(self, terraform_files: Dict[str, str]) -> Tuple[List[str], List[str]]:
        exact_dup: List[str] = []
        logical_dup: List[str] = []
        resource_index: Dict[Tuple[str, str], str] = {}
        regex = re.compile(r'resource\s+"([^"]+)"\s+"([^"]+)"\s*\{')

        for fname, content in terraform_files.items():
            for rtype, rname in regex.findall(content):
                key = (rtype, rname)
                if key in resource_index:
                    exact_dup.append(
                        f"Duplicate resource {rtype}.{rname} in {fname}; first in {resource_index[key]}"
                    )
                else:
                    resource_index[key] = fname

        logical_unique = {"aws_vpc", "aws_internet_gateway", "aws_nat_gateway"}
        for ltype in logical_unique:
            occurrences = [f for (rtype, _), f in resource_index.items() if rtype == ltype]
            if len(occurrences) > 1:
                logical_dup.append(f"Multiple {ltype} resources: {occurrences}")

        return exact_dup, logical_dup

    # ---------------- Rich skeleton generation ----------------

    def _fallback_rich_skeleton(self, arch: Dict[str, Any]) -> Dict[str, str]:
        return {f: self._rich_skeleton_content(f, arch) for f in self.CORE_REQUIRED_FILES}

    def _rich_skeleton_content(self, filename: str, arch: Dict[str, Any]) -> str:
        # (Same content as previously provided rich skeleton version; trimmed for brevity)
        # Each file returns meaningful resources/variables.
        # You can customize further based on arch contents if desired.
        if filename == "providers.tf":
            return """terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}
"""
        if filename == "variables.tf":
            return """variable "project" { type = string description = "Project prefix" default = "a2a" }
variable "environment" { type = string description = "Deployment environment" default = "dev" }
variable "aws_region" { type = string description = "AWS region" default = "us-east-1" }
variable "vpc_cidr" { type = string description = "VPC CIDR" default = "10.0.0.0/16" }
variable "public_subnet_cidrs" { type = list(string) description = "Public subnet CIDRs" default = ["10.0.1.0/24","10.0.3.0/24"] }
variable "private_subnet_cidrs" { type = list(string) description = "Private subnet CIDRs" default = ["10.0.2.0/24","10.0.4.0/24"] }
variable "instance_type" { type = string description = "EC2 instance type" default = "t3.micro" }
variable "tags" {
  type = map(string)
  description = "Base tags"
  default = { ManagedBy = "A2A", CostCenter = "ENG" }
}
"""
        if filename == "network.tf":
            return """data "aws_availability_zones" "available" { state = "available" }

resource "aws_vpc" "main" {
  cidr_block           = var.vpc_cidr
  enable_dns_support   = true
  enable_dns_hostnames = true
  tags = merge(var.tags, { Name="${var.project}-vpc", Environment=var.environment, Project=var.project })
}

resource "aws_internet_gateway" "igw" {
  vpc_id = aws_vpc.main.id
  tags   = merge(var.tags, { Name="${var.project}-igw" })
}

resource "aws_subnet" "public" {
  count                   = length(var.public_subnet_cidrs)
  vpc_id                  = aws_vpc.main.id
  cidr_block              = var.public_subnet_cidrs[count.index]
  availability_zone       = data.aws_availability_zones.available.names[count.index]
  map_public_ip_on_launch = true
  tags = merge(var.tags, { Name="${var.project}-public-${count.index+1}", Tier="public" })
}

resource "aws_subnet" "private" {
  count             = length(var.private_subnet_cidrs)
  vpc_id            = aws_vpc.main.id
  cidr_block        = var.private_subnet_cidrs[count.index]
  availability_zone = data.aws_availability_zones.available.names[count.index]
  tags = merge(var.tags, { Name="${var.project}-private-${count.index+1}", Tier="private" })
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id
  route { cidr_block="0.0.0.0/0" gateway_id=aws_internet_gateway.igw.id }
  tags = merge(var.tags, { Name="${var.project}-public-rt" })
}

resource "aws_route_table_association" "public" {
  count          = length(aws_subnet.public)
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}
"""
        if filename == "security.tf":
            return """resource "aws_security_group" "web" {
  name        = "${var.project}-web-sg"
  description = "Web tier SG"
  vpc_id      = aws_vpc.main.id

  ingress { from_port=80 to_port=80 protocol="tcp" cidr_blocks=["0.0.0.0/0"] description="HTTP" }
  ingress { from_port=443 to_port=443 protocol="tcp" cidr_blocks=["0.0.0.0/0"] description="HTTPS" }
  egress  { from_port=0 to_port=0 protocol="-1" cidr_blocks=["0.0.0.0/0"] }

  tags = merge(var.tags, { Name="${var.project}-web-sg" })
}

resource "aws_security_group" "app" {
  name        = "${var.project}-app-sg"
  description = "App tier SG"
  vpc_id      = aws_vpc.main.id

  ingress {
    description     = "App from web tier"
    from_port       = 8080
    to_port         = 8080
    protocol        = "tcp"
    security_groups = [aws_security_group.web.id]
  }

  egress { from_port=0 to_port=0 protocol="-1" cidr_blocks=["0.0.0.0/0"] }

  tags = merge(var.tags, { Name="${var.project}-app-sg" })
}
"""
        if filename == "compute.tf":
            return """data "aws_ami" "amazon_linux" {
  most_recent = true
  owners      = ["amazon"]
  filter { name="name" values=["al2023-ami-*-x86_64"] }
  filter { name="virtualization-type" values=["hvm"] }
}

resource "aws_instance" "web" {
  count                       = length(aws_subnet.public)
  ami                         = data.aws_ami.amazon_linux.id
  instance_type               = var.instance_type
  subnet_id                   = aws_subnet.public[count.index].id
  vpc_security_group_ids      = [aws_security_group.web.id]
  associate_public_ip_address = true
  tags = merge(var.tags, { Name="${var.project}-web-${count.index+1}", Tier="web" })
}

resource "aws_instance" "app" {
  count                  = length(aws_subnet.private)
  ami                    = data.aws_ami.amazon_linux.id
  instance_type          = var.instance_type
  subnet_id              = aws_subnet.private[count.index].id
  vpc_security_group_ids = [aws_security_group.app.id]
  tags = merge(var.tags, { Name="${var.project}-app-${count.index+1}", Tier="app" })
}
"""
        if filename == "storage.tf":
            return """resource "random_id" "bucket_suffix" { byte_length = 4 }

resource "aws_s3_bucket" "static" {
  bucket = "${var.project}-static-${random_id.bucket_suffix.hex}"
  tags   = merge(var.tags, { Name="${var.project}-static", Purpose="static-assets" })
}

resource "aws_dynamodb_table" "app_state" {
  name         = "${var.project}-app-state"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "pk"
  attribute { name="pk" type="S" }
  tags = merge(var.tags, { Name="${var.project}-dynamodb", Purpose="app-state" })
}
"""
        if filename == "databases.tf":
            return """# (Relational database resources go here if architecture requires them.)
# Left intentionally minimal if no RDS/Aurora specified.
"""
        if filename == "outputs.tf":
            return """output "vpc_id" { value = aws_vpc.main.id }
output "public_subnet_ids" { value = aws_subnet.public[*].id }
output "private_subnet_ids" { value = aws_subnet.private[*].id }
output "web_instance_public_ips" { value = aws_instance.web[*].public_ip }
output "app_instance_ids" { value = aws_instance.app[*].id }
output "s3_bucket_name" { value = aws_s3_bucket.static.bucket }
output "dynamodb_table_name" { value = aws_dynamodb_table.app_state.name }
output "web_sg_id" { value = aws_security_group.web.id }
output "app_sg_id" { value = aws_security_group.app.id }
"""
        if filename == "main.tf":
            return """locals {
  common_tags = merge(var.tags, {
    Project     = var.project
    Environment = var.environment
    ManagedBy   = "A2A"
  })
}

data "aws_region" "current" {}
data "aws_caller_identity" "current" {}
"""
        # Unknown optional file fallback
        return f"# Placeholder for {filename} (no resources inferred)\n"

    # ---------------- Outputs augmentation ----------------

    def _ensure_outputs(self, outputs_content: str, terraform_files: Dict[str, str]) -> str:
        # If already has at least one 'output "' block, keep it
        if re.search(r'output\s+"[^"]+"\s*\{', outputs_content):
            return outputs_content
        # Otherwise supply rich skeleton
        return self._rich_skeleton_content("outputs.tf", {})

    # ---------------- Helpers ----------------

    def _strip_markdown_fences(self, content: str) -> str:
        content = re.sub(r'^```[a-zA-Z0-9_-]*\s*', '', content.strip())
        content = re.sub(r'```$', '', content.strip())
        return content.strip()

    def _normalize_content(self, content: str) -> str:
        lines = [ln.rstrip() for ln in content.splitlines()]
        return "\n".join(lines).rstrip() + "\n"
