from typing import Dict, Any


# Supported data types for feature validation
SUPPORTED_TYPES = {
    "float": float,
    "int": int,
    "str": str,
    "bool": bool
}


class SchemaRegistry:
    """
    Manages feature schemas in memory.
    Enforces that incoming feature data matches the registered schema.
    """

    def __init__(self):
        # Structure: { "feature_set_name": { "feature_name": "type" } }
        self._schemas: Dict[str, Dict[str, str]] = {}

    def register(self, feature_set_name: str, schema: Dict[str, str]):
        """
        Register a schema for a feature set.
        Schema format: { "age": "float", "income": "float" }
        """
        # Validate that all types in schema are supported
        for feature, dtype in schema.items():
            if dtype not in SUPPORTED_TYPES:
                raise ValueError(
                    f"Unsupported type '{dtype}' for feature '{feature}'. "
                    f"Supported types: {list(SUPPORTED_TYPES.keys())}"
                )

        self._schemas[feature_set_name] = schema
        print(f"[SchemaRegistry] Registered schema for: {feature_set_name}")

    def get(self, feature_set_name: str) -> Dict[str, str]:
        """Return the schema for a feature set."""
        if feature_set_name not in self._schemas:
            raise ValueError(
                f"No schema found for feature set '{feature_set_name}'. "
                f"Register it first."
            )
        return self._schemas[feature_set_name]

    def exists(self, feature_set_name: str) -> bool:
        """Check if a schema is registered for a feature set."""
        return feature_set_name in self._schemas

    def validate_record(self, feature_set_name: str, record: Dict[str, Any]) -> list:
        """
        Validate a single feature record against the registered schema.
        Returns a list of error messages (empty list means valid).
        """
        schema = self.get(feature_set_name)
        errors = []

        # Check for missing features
        for feature in schema:
            if feature not in record:
                errors.append(f"Missing feature: '{feature}'")

        # Check for unexpected features
        for feature in record:
            if feature not in schema:
                errors.append(f"Unexpected feature: '{feature}' not in schema")

        # Check data types
        for feature, dtype in schema.items():
            if feature in record and record[feature] is not None:
                expected_type = SUPPORTED_TYPES[dtype]
                try:
                    expected_type(record[feature])
                except (ValueError, TypeError):
                    errors.append(
                        f"Feature '{feature}' expected type '{dtype}' "
                        f"but got '{type(record[feature]).__name__}'"
                    )

        return errors

    def list_schemas(self):
        """Return all registered schemas."""
        return self._schemas


# Single shared instance used across the app
schema_registry = SchemaRegistry()