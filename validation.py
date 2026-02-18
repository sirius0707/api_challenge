import jsonschema
from errors import SchemaValidationError


def validate_output_schema(output: dict, schema: dict):
    try:
        jsonschema.validate(instance=output, schema=schema)
    except jsonschema.ValidationError as e:
        raise SchemaValidationError(str(e))