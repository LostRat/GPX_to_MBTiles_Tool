#!/usr/bin/env python3
"""
Test script to verify all imports work correctly
"""
import sys
from pathlib import Path

print("Testing imports...")
print(f"Python: {sys.version}")
print(f"Working directory: {Path.cwd()}")
print()

# Test 1: Import from src/core
print("Test 1: Importing from src/core...")
try:
    sys.path.insert(0, str(Path(__file__).parent / "src"))
    from core import gpx_processor
    print("✓ Successfully imported gpx_processor from src/core")
    print(f"  Module location: {gpx_processor.__file__}")
except ImportError as e:
    print(f"✗ Failed to import: {e}")
    sys.exit(1)

# Test 2: Check key functions exist
print("\nTest 2: Checking key functions...")
functions = [
    'parse_gpx',
    'calculate_tile_coverage',
    'format_tile_spec_as_yaml',
    'download_tiles_to_mbtiles'
]

for func_name in functions:
    if hasattr(gpx_processor, func_name):
        print(f"✓ {func_name} exists")
    else:
        print(f"✗ {func_name} missing")
        sys.exit(1)

# Test 3: Check constants
print("\nTest 3: Checking constants...")
if hasattr(gpx_processor, 'MAX_BUFFER_METERS'):
    print(f"✓ MAX_BUFFER_METERS = {gpx_processor.MAX_BUFFER_METERS}")
else:
    print("✗ MAX_BUFFER_METERS missing")
    sys.exit(1)

print("\n" + "="*50)
print("All tests passed! ✓")
print("="*50)
