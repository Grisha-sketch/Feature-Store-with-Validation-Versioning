import os
from jinja2 import Environment, FileSystemLoader
from datetime import datetime
from typing import Dict, Any


class ReportGenerator:
    """
    Generates HTML validation reports from validation results.
    Uses Jinja2 templates to produce a clean, readable report.
    """

    def __init__(self):
        # Point Jinja2 to the templates folder
        template_dir = os.path.join(os.path.dirname(__file__), "templates")
        self.env = Environment(loader=FileSystemLoader(template_dir))

    def generate(
        self,
        feature_set_name: str,
        version: int,
        validation_result: Dict[str, Any],
        drift_result: Dict[str, Any] = None
    ) -> str:
        """
        Generate an HTML report from validation and drift results.
        Returns the rendered HTML as a string.
        """
        template = self.env.get_template("report.html")

        report_data = {
            "feature_set_name": feature_set_name,
            "version": version,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_records": validation_result.get("total_records", 0),
            "status": validation_result.get("status", "unknown"),
            "missing_values": validation_result.get("missing_values", {}),
            "missing_value_count": validation_result.get("missing_value_count", 0),
            "outliers": validation_result.get("outliers", {}),
            "outlier_count": validation_result.get("outlier_count", 0),
            "schema_errors": validation_result.get("schema_errors", []),
            "drift_result": drift_result
        }

        return template.render(**report_data)

    def save(self, html_content: str, feature_set_name: str, version: int) -> str:
        """
        Save the generated HTML report to disk.
        Returns the file path where it was saved.
        """
        output_dir = "reports/output"
        os.makedirs(output_dir, exist_ok=True)

        filename = f"{feature_set_name}_v{version}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        file_path = os.path.join(output_dir, filename)

        with open(file_path, "w") as f:
            f.write(html_content)

        print(f"[ReportGenerator] Report saved to: {file_path}")
        return file_path


# Single shared instance
report_generator = ReportGenerator()