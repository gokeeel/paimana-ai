#!/usr/bin/env python3
"""
Convert PAIMANA-AI models from joblib to ONNX format.

Usage:
    python convert_models_to_onnx.py

Requirements:
    pip install skl2onnx onnx onnxruntime
"""

import joblib
import numpy as np
from pathlib import Path
from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType
import warnings

warnings.filterwarnings('ignore')

MODEL_DATA_DIR = Path(__file__).parent / "model_data"
N_FEATURES = 48

# Models to convert (joblib_name -> output_name)
MODELS_TO_CONVERT = [
    ("model1_slippage_clf", "model1_slippage_clf"),
    ("model1_slippage_reg", "model1_slippage_reg"),
    ("model2_cost_clf", "model2_cost_clf"),
    ("model2_cost_q50", "model2_cost_q50"),
    ("model2_cost_q90", "model2_cost_q90"),
    ("model1_schedule_risk_6m", "model1_schedule_risk_6m"),
]


def convert_model(joblib_name: str, output_name: str, n_features: int = N_FEATURES):
    """Convert a joblib model to ONNX format."""
    
    joblib_path = MODEL_DATA_DIR / f"{joblib_name}.joblib"
    onnx_path = MODEL_DATA_DIR / f"{output_name}.onnx"
    
    if not joblib_path.exists():
        print(f"  ✗ {joblib_name}.joblib NOT FOUND")
        return False
    
    try:
        # Load joblib model
        print(f"  Loading {joblib_name}.joblib...", end=" ")
        model = joblib.load(joblib_path)
        print("✓")
        
        # Define input type: [batch_size, n_features]
        initial_type = [('float_input', FloatTensorType([None, n_features]))]
        
        # Convert to ONNX
        print(f"  Converting to ONNX...", end=" ")
        onnx_model = convert_sklearn(model, initial_types=initial_type, verbose=0)
        print("✓")
        
        # Save ONNX model
        print(f"  Saving to {output_name}.onnx...", end=" ")
        with open(onnx_path, "wb") as f:
            f.write(onnx_model.SerializeToString())
        
        # Get sizes
        joblib_size = joblib_path.stat().st_size / (1024 * 1024)  # MB
        onnx_size = onnx_path.stat().st_size / (1024 * 1024)  # MB
        savings = ((joblib_size - onnx_size) / joblib_size) * 100
        
        print("✓")
        print(f"    Sizes: {joblib_size:.2f} MB → {onnx_size:.2f} MB ({savings:+.1f}%)")
        
        return True
    
    except Exception as e:
        print(f"✗ ERROR: {e}")
        return False


def verify_model(onnx_name: str):
    """Verify ONNX model can be loaded and run inference."""
    import onnxruntime as ort
    
    onnx_path = MODEL_DATA_DIR / f"{onnx_name}.onnx"
    
    try:
        session = ort.InferenceSession(str(onnx_path))
        input_name = session.get_inputs()[0].name
        output_name = session.get_outputs()[0].name
        
        # Run test inference with dummy data
        X_test = np.random.randn(1, N_FEATURES).astype(np.float32)
        result = session.run([output_name], {input_name: X_test})
        
        print(f"    Inference test: ✓ (output shape: {result[0].shape})")
        return True
    
    except Exception as e:
        print(f"    Inference test: ✗ ({e})")
        return False


def main():
    print("=" * 70)
    print("PAIMANA-AI: Convert Models to ONNX Format")
    print("=" * 70)
    print()
    
    if not MODEL_DATA_DIR.exists():
        print(f"ERROR: model_data directory not found at {MODEL_DATA_DIR}")
        return
    
    print(f"Working directory: {MODEL_DATA_DIR}")
    print()
    
    # Check dependencies
    print("Checking dependencies...")
    try:
        import skl2onnx
        import onnxruntime as ort
        print("  ✓ skl2onnx")
        print("  ✓ onnxruntime")
        print()
    except ImportError as e:
        print(f"  ✗ Missing: {e}")
        print("\nInstall with:")
        print("  pip install skl2onnx onnxruntime")
        return
    
    # Convert models
    print("Converting models...")
    print("-" * 70)
    
    successful = 0
    for joblib_name, output_name in MODELS_TO_CONVERT:
        if convert_model(joblib_name, output_name):
            successful += 1
    
    print()
    print("Verifying ONNX models...")
    print("-" * 70)
    
    verified = 0
    for _, output_name in MODELS_TO_CONVERT:
        onnx_path = MODEL_DATA_DIR / f"{output_name}.onnx"
        if onnx_path.exists():
            print(f"  {output_name}.onnx", end=" ")
            if verify_model(output_name):
                verified += 1
        else:
            print(f"  {output_name}.onnx ✗ (file not found)")
    
    print()
    print("=" * 70)
    print(f"Summary: {successful}/{len(MODELS_TO_CONVERT)} models converted")
    print(f"         {verified}/{len(MODELS_TO_CONVERT)} models verified")
    print("=" * 70)
    
    if successful == len(MODELS_TO_CONVERT) and verified == len(MODELS_TO_CONVERT):
        print()
        print("✅ All models converted successfully!")
        print()
        print("Next steps:")
        print("  1. Read ONNX_INTEGRATION_GUIDE.md")
        print("  2. Update backend/app/main.py to use ONNX Runtime")
        print("  3. Update backend/app/services/scoring.py for ONNX inference")
        print("  4. Test predictions match original joblib results")
        print()


if __name__ == "__main__":
    main()
