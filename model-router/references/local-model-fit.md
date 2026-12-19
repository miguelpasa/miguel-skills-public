# Local model fit checklist

Run `python scripts/routing_calc.py local` before downloading any weights. A model that swaps to disk or crawls on low-bandwidth RAM loses to a cheap hosted tier on every axis.

## Quantization formats and engines

| Hardware | Common formats | Typical engines |
|----------|----------------|-----------------|
| Apple Silicon (unified RAM) | MLX (4/6/8-bit), GGUF | `mlx-lm`, `llama.cpp`, Ollama, LM Studio |
| Consumer NVIDIA (RTX 30/40/50) | EXL2, AWQ, GGUF, FP8/FP4 (recent arch) | `llama.cpp`, ExLlamaV2, vLLM, SGLang |
| AMD / CPU-only | GGUF (Q4_K_M / Q5_K_M / Q8_0) | `llama.cpp`, ROCm vLLM |
| Datacentre GPU | FP8, FP4, BF16, AWQ | vLLM, SGLang, TensorRT-LLM |

## Memory, KV cache, and bandwidth math

1. **Weights GB** ≈ `total_params_B × (bits / 8)`. For **MoE models**, *total* parameters govern RAM required, while *active* parameters govern decode speed.
2. **KV cache GB** ≈ `2 × layers × kv_heads × head_dim × context × bytes_per_elem`. Use **KV-cache quantization** (`Q8_0` = 1 byte, `Q4_0` = 0.5 bytes) to fit long contexts without doubling VRAM.
3. **Decode speed (tok/s)** is **memory-bandwidth bound**: `bandwidth_GB_s / active_weight_GB` (real engines achieve ~60–75% of peak bandwidth). A model that fits 100% in slow DDR4/DDR5 RAM can still crawl at 3–6 tok/s.
4. **SSD / CPU offload caveat:** offloading layers across PCIe or NVMe collapses tok/s dramatically; treat SSD-offload demos as unusable for interactive work until benchmarked.

## Pre-download checklist

- [ ] Ran `routing_calc.py local` with target context length and KV quantization.
- [ ] Headroom >= 1.5–2 GB for runtime/OS/context growth.
- [ ] Realistic decode speed meets the job's latency budget (usually >= 20 tok/s interactive).
- [ ] Licence verified for intended commercial/client use (`tool-scout`).
- [ ] Measured against a cheap hosted tier on real tasks (`eval-loop`) — including electricity/hardware cost.
