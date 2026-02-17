# 🚀 QUICK START GUIDE

## How to Run This Code

### Step 1: Setup Environment
```bash
cd bnn-memristor-security
pip install -r requirements.txt
```

### Step 2: Train BNN (Required First Step)
```bash
python train_bnn.py
```
**Time**: ~10-20 minutes (depending on hardware)
**Output**: 
- models/bnn_mnist_best.pth (trained model)
- models/bnn_weights.npz (binary weights)
- models/bn_params.npz (batch norm parameters)

### Step 3: Run Security Experiments (Main Results)
```bash
python test_security.py
```
**Time**: ~30-60 minutes
**Output**:
- results/row_inversion_results.npz
- results/column_inversion_results.npz
- results/swapping_results.npz
- results/*_security_results.png (visualizations)
- results/visualizations/ (transformation visualizations)

This replicates Tables I, II, and III from the paper!

### Step 4: Generate Visualizations (Optional)
```bash
python visualize_memristor.py
```
**Time**: ~1-2 minutes
**Output**:
- results/bnn_architecture.png
- results/memristor_cell_details.png
- results/crossbar_visualizations/ (per-layer crossbars)
- results/protected_comparison/ (security comparison)
- results/mvm_demo/ (MVM demonstration)

## 📊 Expected Results

### Training (Step 2)
```
Epoch 20:
  Train Loss: 0.0234, Train Acc: 98.23%
  Test Loss: 0.0456, Test Acc: 96.74%
  >>> Best model saved
```

### Security Testing (Step 3)
```
ROW INVERSION:
Transformed layers              PUF key length    Accuracy
----------------------------------------------------------
None (without PUF protection)   0                 96.74%
FC 1                           784               9.83%
FC 2                           512               8.28%
FC 3                           512               13.49%
FC 1,2,3                       784+512+512       11.13%

COLUMN INVERSION:
Transformed layers              PUF key length    Accuracy
----------------------------------------------------------
None (without PUF protection)   0                 96.74%
FC +BN 1                       512               10.71%
FC +BN 2                       512               7.35%
FC +BN 3                       512               13.8%
FC + BN 1,2,3                  3×512             10.2%

SWAPPING:
Transformed layers              PUF key length    Accuracy
----------------------------------------------------------
None (without PUF protection)   0                 96.74%
FC +BN 1                       256               79.79%
FC +BN 2                       256               88.4%
FC +BN 3                       256               94.57%
FC + BN 1,2,3                  3×256             52.96%
```

## 🎯 Key Takeaways

1. **Without protection**: 96.74% accuracy
2. **With all layers protected**: 
   - Row inversion: ~11% (near random)
   - Column inversion: ~10% (near random)
   - Swapping: ~53% (still significantly degraded)

3. **Security**: Transforming all layers makes stolen weights useless without PUF key!

## 🔍 Understanding the Files

### Core Implementation
- `utils/memristor.py` - Simulates RRAM crossbar arrays
- `utils/puf.py` - Implements PUF for key generation
- `security/inversion.py` - Row/column inversion schemes
- `security/swapping.py` - Swapping schemes

### Experiment Scripts
- `train_bnn.py` - Train BNN on MNIST
- `test_security.py` - **MAIN EXPERIMENT** - Test all security schemes
- `visualize_memristor.py` - Create visualizations

### Output Files
- `models/` - Trained weights and parameters
- `results/` - Experimental results and figures
- `data/` - MNIST dataset (auto-downloaded)

## 💡 Tips

### For Quick Testing
Reduce number of PUF keys in test_security.py:
```python
# Line 300: Change from 10 to 3 for faster testing
test_security_scheme('row_inversion', num_puf_keys=3)
```

### For Better Visualizations
Increase resolution in visualization.py:
```python
# Change dpi=300 to dpi=600 for publication-quality figures
plt.savefig(save_path, dpi=600, bbox_inches='tight')
```

### For Different Datasets
The code is modular - replace MNIST loader in train_bnn.py with your dataset!

## ❓ FAQ

**Q: How long does everything take?**
A: Training: 10-20 min, Security tests: 30-60 min, Visualizations: 1-2 min

**Q: Can I run without GPU?**
A: Yes! Training uses PyTorch (CPU ok). Security tests use NumPy (CPU only).

**Q: The results don't exactly match the paper?**
A: Normal! Small variations due to random initialization and simulation differences.

**Q: How is the memristor simulated?**
A: We model resistance states (LRS/HRS) and device variability. MVM is done with differential current measurement.

**Q: How is the PUF simulated?**
A: We model manufacturing variations using random seeds. Real PUFs use actual device physics.

**Q: Can I use this for real hardware?**
A: This is a simulation. For real RRAM, you'd need actual device programming and measurement.

## 🐛 Common Issues

**"FileNotFoundError: models/bnn_weights.npz"**
→ Run `python train_bnn.py` first!

**"CUDA out of memory"**
→ Reduce batch_size in train_bnn.py to 64 or 32

**"Evaluation is slow"**
→ Normal - processing 10,000 test images in memristor simulation takes time

**Import errors**
→ Make sure you're in bnn-memristor-security/ directory and ran `pip install -r requirements.txt`

---

## 📁 Complete File List

```
bnn-memristor-security/
├── README.md                    ← Detailed documentation
├── QUICK_START.md              ← This file
├── requirements.txt            ← Dependencies
├── train_bnn.py               ← Step 2: Train BNN
├── test_security.py           ← Step 3: Main experiments
├── visualize_memristor.py     ← Step 4: Visualizations
├── utils/
│   ├── __init__.py
│   ├── memristor.py           ← RRAM crossbar simulation
│   ├── puf.py                 ← PUF implementation
│   └── visualization.py       ← Plotting functions
├── security/
│   ├── __init__.py
│   ├── inversion.py           ← Inversion schemes
│   └── swapping.py            ← Swapping schemes
├── data/                       ← MNIST (auto-created)
├── models/                     ← Trained models (created by train_bnn.py)
└── results/                    ← Outputs (created by test_security.py)
```

---

**Ready to start? Run the commands in order and explore the results! 🎉**
