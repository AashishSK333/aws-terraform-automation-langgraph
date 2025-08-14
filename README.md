# A2A Framework - Architecture to Automation

The **A2A (Architecture to Automation) Framework** is a LangGraph-based multi-agent system that automatically converts AWS architecture diagrams into production-ready Terraform Infrastructure as Code.

## 🚀 Features

- **Multi-Agent Architecture**: Uses Gemini, GPT-4o, and Claude agents working in sequence
- **Quality Gates**: Built-in evaluation system with 80% threshold scoring
- **Production-Ready Output**: Generates complete Terraform configurations with best practices
- **LangGraph Orchestration**: Robust workflow management with state persistence
- **JSON-First Design**: Structured data flow between agents for reliability

## 📋 Prerequisites

- Python 3.11+
- API keys for:
  - OpenAI (GPT-4o)
  - Anthropic (Claude)
  - Google (Gemini)

## 🛠️ Installation

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd aws-terraform-3-LangGraph
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

## 🎯 Usage

### Basic Usage

```bash
# Run with a sample diagram
python main.py examples/sample_diagrams/architecture.png

# Run with custom threshold
python main.py diagram.png --threshold 85

# Run with debug logging
python main.py diagram.png --log-level DEBUG
```

### Command Line Options

```bash
python main.py --help
```

- `image_path`: Path to AWS architecture diagram (PNG, JPG, etc.)
- `--threshold`: Quality gate threshold percentage (default: 80%)
- `--log-level`: Logging level (DEBUG, INFO, WARNING, ERROR)
- `--output-dir`: Output directory for Terraform files

## 🔄 Workflow Steps

The A2A Framework follows a 4-step process with quality gates:

### Step 1: Image Parsing (Gemini Agent)
- Analyzes AWS architecture diagram
- Identifies services, data flows, and network architecture
- Outputs structured JSON with confidence scoring

### Step 2: Quality Gate 1 (GPT-4o Agent)
- Evaluates parsing quality against criteria
- Scores analysis on completeness, accuracy, relationships
- **Gate Decision**: Continue if score ≥ 80%, otherwise terminate

### Step 3: Terraform Generation (Claude Agent)
- Converts JSON analysis to Terraform code
- Generates multiple .tf files (main, variables, outputs, security)
- Implements AWS best practices and security configurations

### Step 4: Quality Gate 2 (GPT-4o Agent)
- Evaluates Terraform code quality and accuracy
- Checks implementation against original requirements
- **Final Decision**: Mark as deployment-ready if score ≥ 80%

## 📁 Output Structure

```
output/terraform/run_YYYYMMDD_HHMMSS/
├── main.tf           # Core infrastructure resources
├── variables.tf      # Input variables and defaults
├── outputs.tf        # Resource outputs and references
├── security.tf       # Security groups and IAM
├── data.tf          # Data sources and lookups
├── metadata.json    # Generation metadata
└── README.md        # Usage instructions
```

## ⚙️ Configuration

### Quality Thresholds
- Default threshold: 80%
- Configurable via command line or environment variables
- Separate evaluation for parsing and Terraform generation

### Model Configuration
- **Gemini**: Image analysis and service identification
- **GPT-4o**: Quality evaluation and scoring
- **Claude**: Terraform code generation

### 🔍 LangSmith Tracing (Optional)

Enable structured tracing of all workflow nodes:

1. **Set environment variables in `.env`:**
   ```bash
   LANGCHAIN_TRACING_V2=true
   LANGCHAIN_API_KEY=your_langsmith_api_key_here
   LANGCHAIN_PROJECT=A2A-Framework
   ```

2. **Run the workflow:**
   ```bash
   python main.py examples/sample_diagrams/architecture.png
   ```

3. **Open the LangSmith UI** to inspect the run traces with detailed node execution, timing, and state transitions.

**Disable tracing** by setting `LANGCHAIN_TRACING_V2=false` or removing `LANGCHAIN_API_KEY`.

### Directory Structure
```
src/
├── agents/          # AI agent implementations
├── graph/           # LangGraph workflow and state
├── config/          # Configuration and settings
└── utils/           # Utility functions

examples/            # Sample architecture diagrams
output/              # Generated Terraform files and logs
tests/               # Test suite
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src

# Run specific test file
pytest tests/test_workflow.py
```

## 📊 Monitoring and Logs

- Structured logging with timestamps
- Agent execution tracking
- Quality score monitoring
- Error handling and recovery

Log files are stored in `output/logs/` with format:
```
a2a_framework_YYYYMMDD_HHMMSS.log
```

## 🔧 Development

### Adding New Agents

1. Inherit from `BaseAgent` class
2. Implement `_process()` and `_validate_input()` methods
3. Add to workflow graph
4. Update state management

### Extending Workflows

1. Add new nodes to `TerraformWorkflowGraph`
2. Update state schema in `state.py`
3. Implement conditional edges for quality gates
4. Test with sample diagrams

## 🛡️ Security Considerations

- API keys stored in environment variables
- Input validation for all data
- Secure Terraform code generation
- Proper error handling and logging

## 📈 Performance Optimization

- Async operations for all external calls
- LangGraph state persistence
- Optimized image processing
- Caching for repeated operations

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Add tests for new functionality
4. Submit pull request

## 📄 License

[Add your license information here]

## 🆘 Support

For issues and questions:
1. Check the logs in `output/logs/`
2. Review configuration in `.env`
3. Validate API keys and permissions
4. Check sample diagrams in `examples/`

## 🎉 Examples

Try the framework with provided sample diagrams:

```bash
# Example 1: Basic web application
python main.py examples/sample_diagrams/webapp.png

# Example 2: Microservices architecture
python main.py examples/sample_diagrams/microservices.png

# Example 3: Data pipeline
python main.py examples/sample_diagrams/datapipeline.png
```

---

**A2A Framework** - Transforming architecture diagrams into infrastructure code with AI-powered automation.
