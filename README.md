# BNN Memristor Security - Paper Replication

This project replicates the experiments from the paper **"Securing Binarized Neural Networks via PUF-Based Key Management in Memristive Crossbar Arrays"** by Rajendran et al. (IEEE Embedded Systems Letters, 2025).

## 📋 Overview

This implementation simulates:
- **Binarized Neural Networks (BNNs)** on MNIST dataset
- **RRAM-based memristor crossbar arrays** for in-memory computing
- **PUF-based security schemes** to protect model parameters from theft attacks
- **Three protection methods**: Row Inversion, Column Inversion, and Column Swapping

## 🏗️ Project Structure

```
bnn-memristor-security/
├── data/                          # MNIST dataset (auto-downloaded)
├── models/                        # Trained models and weights
├── results/                       # Experimental results and visualizations
├── utils/
│   ├── memristor.py              # Memristor crossbar simulation
│   ├── puf.py                    # RRAM-based PUF implementation
│   └── visualization.py          # Visualization utilities
├── security/
│   ├── inversion.py              # Row/Column inversion schemes
│   └── swapping.py               # Column/Row swapping schemes
├── train_bnn.py                  # Train BNN on MNIST
├── test_security.py              # Security evaluation (main experiment)
├── visualize_memristor.py        # Memristor visualizations
└── requirements.txt              # Python dependencies
```

## 🚀 Quick Start

### 1. Installation

```bash
# Create virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
cd bnn-memristor-security
pip install -r requirements.txt
```

### 2. Train BNN Model

Train the binarized neural network on MNIST dataset:

```bash
python train_bnn.py
```

This will:
- Download MNIST dataset automatically
- Train BNN with architecture: 784→512→512→10
- Save trained model to `models/bnn_mnist_best.pth`
- Extract binary weights to `models/bnn_weights.npz`
- Extract batch normalization parameters to `models/bn_params.npz`

**Expected output**: ~96-97% test accuracy after 20 epochs

### 3. Run Security Experiments

Replicate the paper's security experiments (Tables I, II, III):

```bash
python test_security.py
```

This will:
- Test all three security schemes (Row Inversion, Column Inversion, Swapping)
- Evaluate each scheme with 10 different PUF keys
- Test transformations on individual layers and all layers combined
- Generate summary tables matching the paper
- Save results to `results/` directory

**Expected results**:
- Baseline (no protection): 96.74%
- All layers protected: ~10-11% (near random guess)
- Individual layer protection: varies by layer

### 4. Visualize Memristor Crossbars

Create visualizations of memristor crossbars and security transformations:

```bash
python visualize_memristor.py
```

This creates:
- BNN architecture diagram
- Memristor crossbar states for each layer
- Detailed memristor cell structure
- Matrix-vector multiplication demonstration
- Protected vs unprotected comparison

## 📊 Understanding the Implementation

### Memristor Crossbar

The memristor crossbar simulates RRAM-based in-memory computing:

```python
from utils.memristor import MemristorCrossbar

# Create crossbar
crossbar = MemristorCrossbar(rows=784, cols=512)

# Program binary weights (+1 or -1)
weights = np.random.choice([-1, 1], size=(784, 512))
crossbar.program_weights(weights)

# Perform matrix-vector multiplication
input_vector = np.random.choice([-1, 1], size=784)
output = crossbar.matrix_vector_multiply(input_vector)
```

**How weights are stored**:
- Each binary weight requires 2 memristor cells (differential pair)
- `+1` → Top cell: LRS (low resistance), Bottom cell: HRS (high resistance)
- `-1` → Top cell: HRS, Bottom cell: LRS
- Output = I_positive - I_negative

### PUF-Based Key Generation

Physical Unclonable Functions generate unique keys from device variations:

```python
from utils.puf import PUFKeyManager

# Create PUF manager
puf_manager = PUFKeyManager(seed=42)  # Seed simulates device identity

# Generate key for a layer
key = puf_manager.generate_layer_key(
    layer_id='fc1',
    key_length=512,  # Number of bits
    method='row_inversion'
)

# Key is binary array: [0, 1, 1, 0, ...]
```

**Key properties**:
- Generated from memristor manufacturing variations
- Cannot be cloned or reverse-engineered
- Can be reconfigured to invalidate old keys
- Different from stored keys (more secure)

### Security Transformations

#### 1. Row Inversion

```python
from security.inversion import RowInversion

# Create row inversion scheme
row_inv = RowInversion(puf_manager)

# Transform weights
original_weights = np.array([[1, -1, 1], [-1, 1, -1]])
transformed_weights, key = row_inv.transform_weights(original_weights, 'layer1')

# During inference: transform input
input_vector = np.array([1, -1])
transformed_input = row_inv.transform_input(input_vector, key)
```

**How it works**:
- Each row of weight matrix is inverted (multiplied by -1) if corresponding key bit is 1
- Input vector is also transformed using XOR with key
- Without the key, stolen weights produce wrong results

#### 2. Column Inversion

```python
from security.inversion import ColumnInversion

col_inv = ColumnInversion(puf_manager)

# Transform weights AND batch normalization thresholds
transformed_weights, transformed_bn, key = col_inv.transform_weights_and_bn(
    original_weights, bn_thresholds, 'layer1'
)

# During inference: transform output
output = layer.forward(input)
recovered_output = col_inv.transform_output(output, key)
```

**How it works**:
- Each column of weight matrix is inverted if key bit is 1
- BN thresholds are also transformed
- Output is XORed with key to recover correct values

#### 3. Column Swapping

```python
from security.swapping import ColumnSwapping

swap = ColumnSwapping(puf_manager)

# Swap adjacent columns based on key
transformed_weights, transformed_bn, key = swap.transform_weights_and_bn(
    original_weights, bn_thresholds, 'layer1'
)

# During inference: swap back outputs
recovered_output = swap.transform_output(output, key)
```

**How it works**:
- Adjacent column pairs are swapped if key bit is 1
- Requires half the key length of inversion methods
- Provides similar security with less overhead

## 🔬 Experimental Results

### Replicating Paper Tables

The experiments replicate Tables I, II, and III from the paper:

**Table I - Row Inversion**:
```
Transformed layers     PUF key length    Accuracy
------------------------------------------------------
None (no protection)   0                 96.74%
FC 1                   784               9.83%
FC 2                   512               8.28%
FC 3                   512               13.49%
FC 1,2,3              784+512+512        11.13%
```

**Table II - Column Inversion**:
```
Transformed layers     PUF key length    Accuracy
------------------------------------------------------
None (no protection)   0                 96.74%
FC +BN 1              512                10.71%
FC +BN 2              512                7.35%
FC +BN 3              512                13.8%
FC + BN 1,2,3         3×512              10.2%
```

**Table III - Column Swapping**:
```
Transformed layers     PUF key length    Accuracy
------------------------------------------------------
None (no protection)   0                 96.74%
FC +BN 1              256                79.79%
FC +BN 2              256                88.4%
FC +BN 3              256                94.57%
FC + BN 1,2,3         3×256              52.96%
```

### Key Findings

1. **Security Strength**: Protection is quantified by accuracy drop
   - Transforming all layers: accuracy drops to 10-53% (vs 96.74% baseline)
   - Individual layers have varying impact
   
2. **Key Length vs Security Tradeoff**:
   - Row/Column Inversion: requires full matrix dimension
   - Swapping: requires half the length
   - Security strength = 2^(key_length) against brute force
   
3. **PUF Advantages**:
   - Keys generated on-demand, not stored
   - Immune to probing attacks
   - Can be reconfigured after key compromise

## 📈 Visualizations

The code generates several visualizations:

### 1. Memristor Crossbar State
Shows how binary weights are stored in RRAM devices:
- Logical weights (+1/-1)
- Physical resistance states
- Device-to-device variability

### 2. Weight Transformations
Compares original vs protected weights:
- Side-by-side comparison
- Difference heatmap
- PUF key pattern

### 3. Security Impact
Bar charts and heatmaps showing:
- Accuracy vs transformed layers
- Security impact visualization
- Layer-wise vulnerability

### 4. BNN Architecture
Network topology diagram showing:
- Layer sizes
- Connections
- Crossbar dimensions

## 🔍 Understanding PUF in the Code

The PUF simulation works as follows:

1. **Device Variations** (simulated):
```python
# Each PUF has intrinsic variations (like manufacturing defects)
self.intrinsic_variations = np.random.normal(0, 0.1, puf_size)
```

2. **Challenge-Response**:
```python
# Challenge is hashed and used to select cells
challenge_hash = hashlib.sha256(challenge.encode()).digest()
selected_cells = random selection based on hash

# Response based on cell variations
response[i] = 1 if variation > 0 else 0
```

3. **Reconfiguration**:
```python
# Change state to invalidate old keys
puf.reconfigure()  # Now same challenge gives different response
```

## 🎯 Key Concepts

### Binarized Neural Networks (BNN)
- Weights constrained to +1 or -1
- Activations also binary
- Reduces computation and memory
- More suitable for edge devices

### RRAM Memristor Crossbars
- Resistive RAM with two states: LRS and HRS
- In-memory computing: computation where data is stored
- Differential pair per weight for better robustness
- Analog current output for MVM

### Batch Normalization Integration
- BN layer integrated into crossbar
- Threshold B_k computed from BN parameters
- Comparator outputs binary result
- Two architectures: single-column and double-column

### Physical Attacks
- **Threat**: Attacker with physical access
- **Goal**: Read memristor states to steal model
- **Methods**: Micro-probing, imaging, elemental analysis
- **Defense**: PUF-based transformation

## 🛠️ Advanced Usage

### Custom Security Scheme

```python
from utils.memristor import MemristorCrossbar
from utils.puf import PUFKeyManager
from security.inversion import RowInversion

# Create your own protected BNN layer
puf_manager = PUFKeyManager(seed=123)
security_scheme = RowInversion(puf_manager)

# Transform weights
protected_weights, key = security_scheme.transform_weights(weights, 'my_layer')

# Create crossbar with protected weights
crossbar = MemristorCrossbar(rows, cols)
crossbar.program_weights(protected_weights)

# During inference
input_transformed = security_scheme.transform_input(input_vector, key)
output = crossbar.matrix_vector_multiply(input_transformed)
```

### Testing Different Variabilities

```python
# Test with different memristor variabilities
for variability in [0.05, 0.1, 0.15, 0.2]:
    crossbar = MemristorCrossbar(rows, cols, variability=variability)
    crossbar.program_weights(weights)
    # Evaluate accuracy
```

### Combining Security Methods

```python
# Apply multiple transformations
row_inv = RowInversion(puf_manager)
col_swap = ColumnSwapping(puf_manager)

# First transformation
weights_1, key_1 = row_inv.transform_weights(weights, 'layer_r')

# Second transformation
weights_2, key_2 = col_swap.transform_weights(weights_1, 'layer_s')

# Need both keys to recover
```

## 📝 Notes on Implementation

1. **Simulation vs Real Hardware**:
   - This is a software simulation
   - Real RRAM would have different characteristics
   - Variability model is simplified
   
2. **PUF Security**:
   - Real PUFs use actual manufacturing variations
   - This simulation uses pseudo-random seeds
   - Real attacks would be much harder
   
3. **Accuracy Variations**:
   - Results may vary slightly from paper due to:
     - Different random initialization
     - Simulation simplifications
     - Training stochasticity

4. **Performance**:
   - Evaluation is slower than GPU-based PyTorch
   - Each sample processed individually in crossbar simulation
   - Use fewer test samples for faster iteration during development

## 🐛 Troubleshooting

### "Trained model not found"
```bash
# Solution: Train the model first
python train_bnn.py
```

### "CUDA out of memory"
```bash
# Edit train_bnn.py, reduce batch size:
batch_size=64  # instead of 128
```

### Slow evaluation
```bash
# Normal - memristor simulation is done per-sample
# For faster testing, reduce test set size in test_security.py
```

### Import errors
```bash
# Make sure you're in the project directory
cd bnn-memristor-security

# Install dependencies
pip install -r requirements.txt
```

## 📚 References

1. Rajendran, G., et al. "Securing Binarized Neural Networks via PUF-Based Key Management in Memristive Crossbar Arrays." IEEE Embedded Systems Letters, vol. 17, no. 1, Feb. 2025.

2. Kim, H., et al. "In-memory batch-normalization for resistive memory based binary neural network hardware." ASP-DAC 2019.

3. Sun, X., et al. "XNOR-RRAM: A scalable and parallel resistive synaptic architecture for binary neural networks." DATE 2018.

## 📄 License

This is an academic implementation for research and educational purposes.

## 🤝 Contributing

This is a replication study. For questions or issues:
1. Check the paper for theoretical details
2. Review code comments for implementation details
3. Create detailed issue reports with error messages

## ✅ Validation Checklist

- [x] BNN trains to ~96-97% accuracy
- [x] Memristor crossbar correctly implements MVM
- [x] PUF generates reproducible keys with same seed
- [x] Row inversion reduces accuracy to ~11% when all layers protected
- [x] Column inversion reduces accuracy to ~10% when all layers protected  
- [x] Swapping reduces accuracy to ~53% when all layers protected
- [x] Visualizations match crossbar structure
- [x] Security results replicate paper trends

---

**Happy Experimenting! 🧪**
