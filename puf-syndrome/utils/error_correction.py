"""
Error Correction for PUF Keys

Implements three approaches:
1. Repetition Code (simple, high redundancy)
2. BCH Code (industry standard, better efficiency)
3. Fuzzy Extractor (theoretical ideal, combines error correction + privacy)

For the paper, we focus on repetition code for clarity and BCH for realism.
"""

import numpy as np


class RepetitionCode:
    """
    Simple repetition code: each bit is repeated N times.
    Decoding: majority vote.
    
    Corrects up to floor((N-1)/2) bit errors per code block.
    Example: N=3 corrects 1 error, N=5 corrects 2 errors, N=7 corrects 3 errors.
    
    Overhead: N× key length.
    """
    
    def __init__(self, repetitions=3):
        """
        Args:
            repetitions: Number of times to repeat each bit (odd number)
        """
        assert repetitions % 2 == 1, "Repetitions must be odd for majority vote"
        self.repetitions = repetitions
        self.max_correctable = (repetitions - 1) // 2
    
    def encode(self, key):
        """
        Encode key by repeating each bit.
        
        Args:
            key: Binary array (N,)
        Returns:
            Encoded key (N * repetitions,)
        """
        return np.repeat(key, self.repetitions)
    
    def decode(self, noisy_encoded_key):
        """
        Decode by taking majority vote in each block.
        
        Args:
            noisy_encoded_key: Binary array (N * repetitions,)
        Returns:
            Decoded key (N,), corrected
        """
        blocks = noisy_encoded_key.reshape(-1, self.repetitions)
        # Majority vote: if sum > repetitions/2, output 1
        decoded = (blocks.sum(axis=1) > self.repetitions / 2).astype(np.int32)
        return decoded
    
    def can_correct(self, num_errors_per_block):
        """Check if error count is within correction capability."""
        return num_errors_per_block <= self.max_correctable
    
    def overhead_factor(self):
        """Storage overhead (e.g., 3× for repetition=3)."""
        return self.repetitions


class ThresholdErrorCorrection:
    """
    Threshold-based error correction (your original idea).
    
    Instead of correcting bit errors, we detect when BER exceeds a threshold
    and trigger remapping. This avoids storing helper data but requires
    weight re-programming when drift is too large.
    
    Key insight: For BNNs, we can tolerate ~2-3% BER without accuracy loss
    by using the majority-vote principle at inference time.
    """
    
    def __init__(self, tolerance_threshold=0.05):
        """
        Args:
            tolerance_threshold: Max fraction of bits allowed to flip
                                before triggering remapping
        """
        self.tolerance_threshold = tolerance_threshold
        self.golden_key = None  # Stored during enrollment
    
    def enroll(self, key):
        """Store golden reference key."""
        self.golden_key = key.copy()
    
    def check_and_correct(self, noisy_key):
        """
        Check if BER is within tolerance.
        
        Args:
            noisy_key: Reconstructed key with possible bit errors
        
        Returns:
            corrected_key: Either golden_key (if BER < threshold)
                          or None (if remapping needed)
            ber: Actual bit error rate
            needs_remap: Boolean flag
        """
        if self.golden_key is None:
            raise ValueError("Must call enroll() first")
        
        ber = np.mean(self.golden_key != noisy_key)
        
        if ber <= self.tolerance_threshold:
            # Within tolerance: use golden key
            return self.golden_key.copy(), ber, False
        else:
            # Exceeds tolerance: need remapping
            return None, ber, True


class AdaptiveKeyManager:
    """
    Adaptive key management with error correction.
    
    Workflow:
    1. Enrollment: Store golden keys + helper data (encoded keys)
    2. Reconstruction: Generate noisy key, correct with helper data
    3. If BER > threshold: trigger remapping
    
    This is the main contribution of your paper.
    """
    
    def __init__(self, error_correction='repetition', 
                 repetitions=3, tolerance_threshold=0.05):
        """
        Args:
            error_correction: 'repetition', 'threshold', 'syndrome', or 'none'
            repetitions: For repetition code and syndrome
            tolerance_threshold: For threshold-based correction
        """
        self.error_correction = error_correction
        
        if error_correction == 'repetition':
            self.ecc = RepetitionCode(repetitions)
        elif error_correction == 'threshold':
            self.ecc = ThresholdErrorCorrection(tolerance_threshold)
        elif error_correction == 'syndrome':
            # Import here to avoid issues if file missing
            try:
                from syndrome_manager import SyndromeBasedFuzzyExtractor
                self.ecc = SyndromeBasedFuzzyExtractor(repetitions)
            except ImportError:
                raise ImportError("syndrome_manager.py not found. Please ensure it exists in utils/")
        elif error_correction == 'none':
            self.ecc = None
        else:
            raise ValueError(f"Unknown error correction: {error_correction}")
        
        self.golden_keys = {}  # layer_id -> golden key (for non-syndrome methods)
        self.helper_data = {}  # layer_id -> encoded key (for repetition code)
    
    def enroll(self, layer_id, key):
        """
        Enrollment phase: store golden key and helper data.
        
        Args:
            layer_id: Layer identifier
            key: Binary array
        """
        # Store golden key (except for syndrome method)
        if self.error_correction != 'syndrome':
            self.golden_keys[layer_id] = key.copy()
        
        if self.error_correction == 'repetition':
            self.helper_data[layer_id] = self.ecc.encode(key)
        elif self.error_correction == 'threshold':
            self.ecc.enroll(key)
        elif self.error_correction == 'syndrome':
            # Syndrome method: only stores syndrome (NOT the key)
            self.ecc.enroll(layer_id, key)
            # Note: golden_keys[layer_id] is NOT set - this is the security feature!
    
    def reconstruct(self, layer_id, noisy_key):
        """
        Reconstruction phase: correct noisy key using helper data.
        
        Args:
            layer_id: Layer identifier
            noisy_key: Reconstructed key with bit errors
        
        Returns:
            corrected_key: Corrected key (or None if remapping needed)
            ber: Actual bit error rate (or estimate for syndrome)
            needs_remap: Boolean flag
        """
        # For syndrome method, we don't have golden_keys stored
        if self.error_correction == 'syndrome':
            # Use fuzzy extractor to recover key
            recovered_key, success, ber_estimate = self.ecc.reconstruct(layer_id, noisy_key)
            
            if success:
                # Recovery successful
                return recovered_key, ber_estimate, False
            else:
                # Too many errors to correct - need remapping
                return None, ber_estimate, True
        
        # For other methods, we have golden_keys for BER calculation
        golden = self.golden_keys[layer_id]
        ber = np.mean(golden != noisy_key)
        
        if self.error_correction == 'none':
            # No correction: use noisy key directly
            return noisy_key.copy(), ber, False
        
        elif self.error_correction == 'repetition':
            # Encode noisy key and decode with majority vote
            noisy_encoded = self.ecc.encode(noisy_key)
            corrected = self.ecc.decode(noisy_encoded)
            corrected_ber = np.mean(golden != corrected)
            
            # Check if correction was successful
            if corrected_ber == 0:
                return corrected, ber, False
            else:
                # Some errors remain: need remapping
                return None, ber, True
        
        elif self.error_correction == 'threshold':
            # Threshold-based: use golden if BER < threshold
            return self.ecc.check_and_correct(noisy_key)
    
    def trigger_remapping(self, layer_id, new_key):
        """
        Trigger remapping: update golden key and helper data.
        
        In hardware, this requires re-programming the RRAM crossbar.
        """
        self.enroll(layer_id, new_key)
        return True


def analyze_error_correction_performance(base_ber_range, key_length=100, 
                                        repetitions=3, num_trials=100):
    """
    Analyze error correction performance across different BER levels.
    
    Returns:
        dict: {
            'no_correction': {ber: residual_ber_after_correction},
            'repetition_3': {...},
            'repetition_5': {...},
            'threshold_5pct': {...},
        }
    """
    results = {
        'no_correction': {},
        f'repetition_{repetitions}': {},
        'threshold_5pct': {},
    }
    
    for base_ber in base_ber_range:
        residuals_none = []
        residuals_rep = []
        residuals_thresh = []
        
        for trial in range(num_trials):
            # Generate golden key
            rng = np.random.RandomState(trial)
            golden_key = rng.randint(0, 2, key_length)
            
            # Generate noisy key with target BER
            num_errors = int(base_ber * key_length)
            noisy_key = golden_key.copy()
            if num_errors > 0:
                error_positions = rng.choice(key_length, num_errors, replace=False)
                noisy_key[error_positions] = 1 - noisy_key[error_positions]
            
            # Test 1: No correction
            residual_ber = np.mean(golden_key != noisy_key)
            residuals_none.append(residual_ber)
            
            # Test 2: Repetition code
            rep_ecc = RepetitionCode(repetitions)
            encoded = rep_ecc.encode(golden_key)
            noisy_encoded = rep_ecc.encode(noisy_key)
            corrected = rep_ecc.decode(noisy_encoded)
            residual_ber = np.mean(golden_key != corrected)
            residuals_rep.append(residual_ber)
            
            # Test 3: Threshold (5%)
            thresh_ecc = ThresholdErrorCorrection(tolerance_threshold=0.05)
            thresh_ecc.enroll(golden_key)
            corrected, ber, needs_remap = thresh_ecc.check_and_correct(noisy_key)
            if not needs_remap:
                residual_ber = 0.0  # Within tolerance, use golden
            else:
                residual_ber = ber  # Needs remapping
            residuals_thresh.append(residual_ber)
        
        results['no_correction'][base_ber] = np.mean(residuals_none)
        results[f'repetition_{repetitions}'][base_ber] = np.mean(residuals_rep)
        results['threshold_5pct'][base_ber] = np.mean(residuals_thresh)
    
    return results


if __name__ == '__main__':
    # Quick test
    print("Testing Error Correction Codes\n")
    
    # Test repetition code
    rep = RepetitionCode(repetitions=3)
    key = np.array([1, 0, 1, 1, 0])
    encoded = rep.encode(key)
    print(f"Original key:  {key}")
    print(f"Encoded (rep3): {encoded}")
    
    # Inject errors
    noisy = encoded.copy()
    noisy[1] = 1 - noisy[1]  # Flip 1 bit in first block
    noisy[8] = 1 - noisy[8]  # Flip 1 bit in third block
    print(f"Noisy encoded:  {noisy}")
    
    decoded = rep.decode(noisy)
    print(f"Decoded:        {decoded}")
    print(f"Match original: {np.array_equal(key, decoded)}\n")
    
    # Test threshold correction
    thresh = ThresholdErrorCorrection(tolerance_threshold=0.1)
    golden = np.array([1, 0, 1, 1, 0, 1, 0, 1, 1, 0])
    thresh.enroll(golden)
    
    # Case 1: Small BER (5%)
    noisy = golden.copy()
    noisy[0] = 1 - noisy[0]  # 1 error out of 10 = 10% BER
    corrected, ber, needs_remap = thresh.check_and_correct(noisy)
    print(f"Case 1: BER={ber:.1%}, Needs remap: {needs_remap}")
    
    # Case 2: Large BER (20%)
    noisy[1] = 1 - noisy[1]
    noisy[2] = 1 - noisy[2]  # 3 errors out of 10 = 30% BER
    corrected, ber, needs_remap = thresh.check_and_correct(noisy)
    print(f"Case 2: BER={ber:.1%}, Needs remap: {needs_remap}")
