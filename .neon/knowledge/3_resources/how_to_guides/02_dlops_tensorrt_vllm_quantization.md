# How-To Guide: Deterministic GPU Training & TensorRT / vLLM Compilation

1. **Determinisme Seed:** Tetapkan `PYTHONHASHSEED=42`, `torch.manual_seed(42)`, `torch.use_deterministic_algorithms(True)`, dan jalankan minimal 2 *seed runs* (`std <= 0.005`).
2. **Batas VRAM:** Jaga puncak penggunaan VRAM `<= 90%` kapasitas GPU menggunakan *gradient checkpointing* dan *mixed precision* `bf16` tanpa langkah `NaN/Inf`.
3. **Verifikasi Paritas Kompilasi:** Bandingkan keluaran FP32 PyTorch terhadap TensorRT / ONNX Runtime GPU (`max_abs_diff <= 1e-4`) atau vLLM (`KL divergence <= 0.01`, `TTFT P99 <= 800ms`).
