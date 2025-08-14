# GitHub Copilot Instructions for A2A Framework

## Project Overview

This workspace contains the **A2A (Architecture to Automation) Framework** - a LangGraph-based multi-agent system that automatically converts AWS architecture diagrams into production-ready Terraform Infrastructure as Code.

### Framework Purpose
- **Input**: AWS architecture diagram images (PNG, JPG)
- **Output**: Complete Terraform configuration files
- **Workflow**: 4-step automated process with quality gates
- **Agents**: 3 specialized AI agents working in sequence

## Architecture & Technology Stack

### Core Technologies
- **LangGraph**: Workflow orchestration and state management
- **Python 3.11+**: Primary development language
- **Multi-Agent System**: Gemini, GPT-4o, and Claude agents
- **JSON-First Design**: Structured data flow between agents
- **Terraform**: Infrastructure as Code output format

## A2A Framework Workflow

### 4-Step Automated Process

#### Step 1: Image Parsing (Gemini Agent)
- **Input**: Architecture diagram image
- **Process**: 
  - Multi-approach image analysis
  - Service identification and relationship mapping
- **Output**: Structured JSON with AWS services, data flow, and infrastructure requirements
- **Confidence Scoring**: Built-in quality assessment

#### Step 2: Quality Gate 1 (GPT-4o Agent)
- **Input**: JSON architecture analysis from Gemini & architecture diagram image
- **Process**: 
  - Evaluates completeness, relationships, technical details, structure and accuracy of parsed architecture
  - Scores analysis quality (0-100%)
  - Checks against 80% threshold
- **Output**: Evaluation score and detailed feedback
- **Gate Decision**: Continue to Step 3 if score ≥ 80%, otherwise terminate

#### Step 3: Terraform Generation (Claude Agent)
- **Input**: Validated JSON architecture analysis
- **Process**:
  - Converts structured analysis to Terraform code
  - Generates multiple .tf files (main, variables, outputs, security)
  - Implements AWS best practices and security configurations
- **Output**: Production-ready Terraform configuration files
- **Features**: Multi-file generation, security hardening, best practices

#### Step 4: Quality Gate 2 (GPT-4o Agent)
- **Input**: Generated Terraform code + original architecture analysis
- **Process**:
  - Evaluates Terraform code quality and accuracy
  - Checks implementation against original requirements
  - Scores final output (0-100%)
- **Output**: Final evaluation score and deployment readiness assessment
- **Gate Decision**: Mark as ready for deployment if score ≥ 80%

### JSON-Based Communication Flow

```mermaid
graph LR
    A[Image] --> B[Gemini Agent]
    B --> C[JSON Analysis]
    C --> D[GPT-4o Evaluation]
    D --> E{Score ≥ 80%?}
    E -->|Yes| F[Claude Agent]
    E -->|No| G[Terminate]
    F --> H[Terraform Code]
    H --> I[GPT-4o Final Evaluation]
    I --> J[Production Ready TF]
```

## Key Framework Components

### Agent Implementations

#### GeminiAgent (`src/agents/gemini_agent.py`)
```python
# JSON-structured output with confidence scoring
{
  "architecture_analysis": {
    "aws_services": {...},
    "data_flow": {...},
    "network_architecture": {...},
    "terraform_requirements": {...},
    "confidence_scores": {...}
  }
}
```

#### GPT4oAgent (`src/agents/gpt4o_agent.py`)
- Dual-purpose: parsing evaluation + Terraform evaluation
- JSON-aware evaluation criteria
- Threshold-based quality gates (configurable, default 80%)

#### ClaudeAgent (`src/agents/claude_agent.py`)
- JSON input processing and formatting
- Multi-file Terraform generation
- Security-focused code generation
- AWS best practices implementation

### Workflow Management

#### TerraformWorkflowGraph (`src/graph/workflow_graph.py`)
- LangGraph StateGraph implementation
- Async node execution with proper error handling
- Conditional edge routing based on quality scores
- File output management and organization

#### State Management (`src/graph/state.py`)
- Centralized workflow state with typed definitions
- Progress tracking and result aggregation
- Error state management and recovery

## Usage Instructions

### Setup and Configuration

1. **Environment Setup**:
```bash
# Install dependencies
pip install -r requirements.txt

# Configure API keys in .env
OPENAI_API_KEY=your_openai_key
ANTHROPIC_API_KEY=your_anthropic_key  
GOOGLE_API_KEY=your_google_key
EVALUATION_THRESHOLD=80.0
```

2. **Basic Usage**:
```bash
# Run the A2A framework
python main.py path/to/architecture_diagram.png

# Example with provided sample
python main.py examples/sample_diagrams/ArchiAgenticAI3.png
```

### Configuration Options

#### Quality Thresholds (`src/config/settings.py`)
- `EVALUATION_THRESHOLD`: Quality gate threshold (default: 80%)
- `MAX_RETRIES`: Agent retry attempts (default: 3)
- `TERRAFORM_OUTPUT_DIR`: Output directory (default: "output/terraform")

#### Model Configuration
- `GEMINI_MODEL`: Image analysis model (default: "gemini-1.5-pro")
- `GPT4_MODEL`: Evaluation model (default: "gpt-4o")
- `CLAUDE_MODEL`: Code generation model (default: "claude-3-5-sonnet-20241022")

### Output Structure

Generated Terraform files in `output/terraform/`:
```
output/terraform/
├── main.tf           # Core infrastructure resources
├── variables.tf      # Input variables and defaults
├── outputs.tf        # Resource outputs and references
├── security.tf       # Security groups and IAM
└── data.tf          # Data sources and lookups
```

## Development Guidelines

### Agent Development
- **JSON-First**: All agents must produce/consume structured JSON data
- **Error Handling**: Implement graceful fallbacks and detailed error reporting
- **Confidence Scoring**: Include confidence metrics in agent responses
- **Async Operations**: Use async/await for all external API calls

### Workflow Extensions
- **A simplified approach**: create a simple workspace structure for nodes, state, edge etc.
- **Sample Images**: Use provided examples in `examples/sample_diagrams/`

### Logging
- **Structured Logs**: Implement structured logging for all agent activities in output folder

## Quality Assurance
### Quality Improvement
- **Low Scores**: Review agent prompts and evaluation criteria
- **Generation Issues**: Check JSON schema compliance
- **File Output**: Verify Terraform file parsing logic

## Best Practices

### Code Organization
- Keep agents focused on single responsibilities
- Use typed data structures for better reliability
- Implement comprehensive error handling
- Document JSON schemas and data flows

### Performance Optimization
- Use async operations for all external calls
- Implement caching for repeated operations
- Optimize image processing workflows
- Monitor agent response times

### Security Considerations
- Secure API key management
- Validate all external inputs
- Sanitize generated Terraform code
- Implement proper access controls

## Extension Points

### Adding New Cloud Providers
- Extend agent prompts for Azure/GCP
- Update Terraform generation templates
- Modify evaluation criteria for new services

### Advanced Workflows
- Multi-diagram processing
- Incremental updates to existing infrastructure
- Cost optimization recommendations
- Security compliance validation

This A2A framework provides a robust foundation for automated infrastructure code generation from architecture diagrams, with built-in quality gates and production-ready output.