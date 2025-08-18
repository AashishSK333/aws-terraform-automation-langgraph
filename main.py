"""Main entry point for the A2A Framework.
Converts AWS architecture diagrams to Terraform Infrastructure as Code.
"""

import asyncio
import sys
import importlib
from pathlib import Path
from typing import Optional

from src.config.settings import settings
from src.graph.workflow_graph import TerraformWorkflowGraph
from src.utils.logging_utils import setup_logging, WorkflowLogger

# Force reload the claude_agent module
if 'src.agents.claude_agent' in sys.modules:
    importlib.reload(sys.modules['src.agents.claude_agent'])


def validate_image_path(image_path: str) -> bool:
    """Validate that the image file exists and has a supported format."""
    path = Path(image_path)
    
    if not path.exists():
        print(f"Error: Image file does not exist: {image_path}")
        return False
    
    if not path.is_file():
        print(f"Error: Path is not a file: {image_path}")
        return False
    
    supported_formats = {'.png', '.jpg', '.jpeg', '.webp', '.gif'}
    if path.suffix.lower() not in supported_formats:
        print(f"Error: Unsupported image format: {path.suffix}")
        print(f"Supported formats: {', '.join(supported_formats)}")
        return False
    
    return True


def print_usage():
    """Print usage instructions."""
    print("A2A Framework - Architecture to Automation")
    print("Converts AWS architecture diagrams to Terraform code\n")
    print("Usage:")
    print("  python main.py <path_to_architecture_diagram>")
    print("\nExample:")
    print("  python main.py examples/sample_diagrams/ArchiAgenticAI3.png")
    print("\nSupported image formats: PNG, JPG, JPEG, WEBP, GIF")


def print_results(final_state: dict):
    """Print workflow results summary."""
    print("\n" + "="*60)
    print("🚀 A2A FRAMEWORK - EXECUTION SUMMARY")
    print("="*60)
    
    status = final_state.get("status")
    print(f"📊 Final Status: {status.value if status else 'Unknown'}")
    
    # Quality scores summary
    quality_scores = final_state.get("quality_scores", [])
    if quality_scores:
        print(f"\n📋 Quality Gate Results:")
        for i, score in enumerate(quality_scores, 1):
            gate_name = "Parsing Quality" if i == 1 else "Terraform Quality"
            passed = "✅ PASSED" if score.score >= settings.evaluation_threshold else "❌ FAILED"
            print(f"   Gate {i} ({gate_name}): {score.score}% {passed}")
    
    # Output files
    terraform_dir = final_state.get("terraform_output_dir")
    if terraform_dir:
        print(f"\n📁 Generated Terraform Files:")
        print(f"   Directory: {terraform_dir}")
        
        # List generated files
        terraform_path = Path(terraform_dir)
        if terraform_path.exists():
            tf_files = list(terraform_path.glob("*.tf"))
            for tf_file in tf_files:
                print(f"   - {tf_file.name}")
    
    # Log files
    log_files = final_state.get("log_files", {})
    if log_files:
        print(f"\n📋 Detailed Logs:")
        if "markdown_log" in log_files:
            print(f"   Comprehensive Report: {log_files['markdown_log']}")
        if "json_data" in log_files:
            print(f"   Structured Data: {log_files['json_data']}")
    
    # Deployment readiness
    ready_for_deployment = (
        quality_scores and 
        len(quality_scores) == 2 and
        all(score.score >= settings.evaluation_threshold for score in quality_scores) and
        terraform_dir
    )
    
    print(f"\n🚀 Deployment Status:")
    if ready_for_deployment:
        print("   ✅ Ready for Terraform deployment!")
        print("\n💡 Next Steps:")
        print(f"   1. cd {terraform_dir}")
        print("   2. terraform init")
        print("   3. terraform plan")
        print("   4. terraform apply")
        print("\n⚠️  Remember to:")
        print("   - Configure AWS credentials")
        print("   - Review generated files")
        print("   - Test in development environment first")
    else:
        print("   ❌ Manual review required before deployment")
        print("\n🔍 Review the detailed logs for specific issues and recommendations")
    
    print("="*60)


async def main():
    """Main execution function."""
    # Check command line arguments
    if len(sys.argv) != 2:
        print_usage()
        sys.exit(1)
    
    image_path = sys.argv[1]
    
    # Validate image path
    if not validate_image_path(image_path):
        sys.exit(1)
    
    try:
        # Setup logging
        setup_logging(settings.log_level, settings.logs_output_dir)
        workflow_logger = WorkflowLogger("a2a.main")
        
        print("🚀 Starting A2A Framework")
        print(f"📸 Input Image: {image_path}")
        print(f"⚙️  Evaluation Threshold: {settings.evaluation_threshold}%")
        print(f"📁 Output Directory: {settings.terraform_output_dir}")
        print("-" * 60)
        
        workflow_logger.log_agent_start("A2A Workflow", 0)
        
        # Initialize and run workflow
        workflow_graph = TerraformWorkflowGraph()
        final_state = await workflow_graph.run_workflow(image_path)
        
        workflow_logger.log_workflow_complete(
            final_state.get("status", "UNKNOWN").value,
            0  # Total time will be calculated in comprehensive logs
        )
        
        # Print results
        print_results(final_state)
        
        return final_state
        
    except KeyboardInterrupt:
        print("\n⚠️  Workflow interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Workflow failed with error: {e}")
        workflow_logger.log_agent_failure("A2A Workflow", str(e))
        sys.exit(1)


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
