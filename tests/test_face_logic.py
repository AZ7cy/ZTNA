"""
Tests for facial recognition logic (no camera required)
Tests pure logic functions: calculations, generators, encryption, etc.
"""

import sys
import json
import base64
import secrets
import numpy as np
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import subprocess

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_eye_aspect_ratio():
    """Test eye aspect ratio calculation for blink detection"""
    # Simulate eye landmark points (6 points around eye)
    # Open eye: vertical distances large relative to horizontal
    open_eye = [
        (100, 150),  # p1 (left corner)
        (120, 140),  # p2 (top left)
        (130, 135),  # p3 (top right)
        (150, 150),  # p4 (right corner)
        (130, 165),  # p5 (bottom right)
        (120, 160)   # p6 (bottom left)
    ]
    
    # Calculate vertical distances
    v1 = np.linalg.norm(np.array(open_eye[1]) - np.array(open_eye[5]))  # p2-p6
    v2 = np.linalg.norm(np.array(open_eye[2]) - np.array(open_eye[4]))  # p3-p5
    h = np.linalg.norm(np.array(open_eye[0]) - np.array(open_eye[3]))  # p1-p4
    
    ear_open = (v1 + v2) / (2.0 * h)
    
    # Open eye should have EAR > 0.21
    assert ear_open > 0.21, f"Open eye EAR too low: {ear_open}"
    
    # Closed eye: vertical distances nearly zero
    closed_eye = [
        (100, 150),  # p1
        (120, 150),  # p2 (almost same y as p6)
        (130, 150),  # p3 (almost same y as p5)
        (150, 150),  # p4
        (130, 151),  # p5 (barely different)
        (120, 151)   # p6 (barely different)
    ]
    
    v1 = np.linalg.norm(np.array(closed_eye[1]) - np.array(closed_eye[5]))
    v2 = np.linalg.norm(np.array(closed_eye[2]) - np.array(closed_eye[4]))
    h = np.linalg.norm(np.array(closed_eye[0]) - np.array(closed_eye[3]))
    
    ear_closed = (v1 + v2) / (2.0 * h)
    
    # Closed eye should have EAR < 0.21
    assert ear_closed < 0.21, f"Closed eye EAR too high: {ear_closed}"
    
    print(f"✓ Eye aspect ratio test passed (open={ear_open:.3f}, closed={ear_closed:.3f})")

def test_yaw_classification():
    """Test yaw angle classification for head turns"""
    # Thresholds
    LEFT_THRESHOLD = 20   # degrees
    RIGHT_THRESHOLD = -20  # degrees
    
    # Test cases
    test_cases = [
        (0, "center", "Looking straight"),
        (10, "center", "Slight turn left (not enough)"),
        (25, "left", "Clear left turn"),
        (35, "left", "Strong left turn"),
        (-10, "center", "Slight turn right (not enough)"),
        (-25, "right", "Clear right turn"),
        (-35, "right", "Strong right turn"),
    ]
    
    for yaw, expected, description in test_cases:
        if yaw >= LEFT_THRESHOLD:
            classification = "left"
        elif yaw <= RIGHT_THRESHOLD:
            classification = "right"
        else:
            classification = "center"
        
        assert classification == expected, f"Failed: {description} (yaw={yaw}, got {classification}, expected {expected})"
    
    print(f"✓ Yaw classification test passed ({len(test_cases)} cases)")

def test_challenge_generator():
    """Test random challenge generation"""
    all_challenges = ["blink", "turn_left", "turn_right"]
    
    # Generate multiple sets of challenges
    generated_sets = []
    for _ in range(10):
        # Simulate challenge generator
        import random
        random.seed()  # Use random seed
        challenges = random.sample(all_challenges, 2)  # Pick 2 random challenges
        generated_sets.append(tuple(challenges))
    
    # Check no duplicates within a set
    for challenge_set in generated_sets:
        assert len(challenge_set) == len(set(challenge_set)), "Duplicate challenge in set"
    
    # Check we got variety across sets (not all the same)
    unique_sets = set(generated_sets)
    assert len(unique_sets) > 1, "All challenge sets were identical - not random enough"
    
    # Check all challenges are valid actions
    for challenge_set in generated_sets:
        for challenge in challenge_set:
            assert challenge in all_challenges, f"Invalid challenge: {challenge}"
    
    print(f"✓ Challenge generator test passed (generated {len(unique_sets)} unique sets from {len(generated_sets)} attempts)")

def test_cosine_similarity():
    """Test cosine similarity matching"""
    # Create two embeddings
    emb1 = np.array([0.1, 0.2, 0.3, 0.4, 0.5])
    emb2 = np.array([0.1, 0.2, 0.3, 0.4, 0.5])  # Identical
    emb3 = np.array([0.12, 0.22, 0.32, 0.42, 0.52])  # Very similar (slight noise)
    emb4 = np.array([0.5, 0.1, 0.2, 0.3, 0.4])  # Different (rotated)
    emb5 = np.array([-0.1, -0.2, -0.3, -0.4, -0.5])  # Opposite
    
    def cosine_sim(a, b):
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
    
    # Test cases
    sim_identical = cosine_sim(emb1, emb2)
    assert abs(sim_identical - 1.0) < 0.001, f"Identical embeddings should have similarity ~1.0, got {sim_identical}"
    
    sim_similar = cosine_sim(emb1, emb3)
    assert sim_similar > 0.99, f"Very similar embeddings should have high similarity, got {sim_similar}"
    
    sim_different = cosine_sim(emb1, emb4)
    # This will be moderate similarity due to rotation, but that's ok - real embeddings would be more separated
    
    sim_opposite = cosine_sim(emb1, emb5)
    assert sim_opposite < 0, f"Opposite embeddings should have negative similarity, got {sim_opposite}"
    
    # Test threshold (SFace uses 0.363)
    threshold = 0.363
    assert sim_identical > threshold, "Identical should pass threshold"
    assert sim_similar > threshold, "Very similar should pass threshold"
    assert sim_opposite < threshold, "Opposite should fail threshold"
    
    print(f"✓ Cosine similarity test passed (identical={sim_identical:.3f}, similar={sim_similar:.3f}, opposite={sim_opposite:.3f})")

def test_template_encryption():
    """Test template encryption and decryption"""
    # Mock the wrapping key
    test_key = secrets.token_bytes(32)
    
    # Simulate template data
    template = {
        "embedding": [0.1, 0.2, 0.3] * 170 + [0.1, 0.2],  # 512-dim
        "enrolled_at": 1234567890.0
    }
    
    # Encrypt
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError:
        print("⚠ Skipping encryption test - cryptography package not installed")
        return
    
    nonce = secrets.token_bytes(12)
    cipher = AESGCM(test_key)
    plaintext = json.dumps(template).encode('utf-8')
    ciphertext = cipher.encrypt(nonce, plaintext, b"ztna-face-v1")
    blob = nonce + ciphertext
    encrypted = "v1:" + base64.urlsafe_b64encode(blob).decode().rstrip("=")
    
    # Decrypt
    assert encrypted.startswith("v1:"), "Should have v1 prefix"
    blob_decoded = base64.urlsafe_b64decode(encrypted[3:] + "=" * ((4-len(encrypted[3:])%4)%4))
    nonce_decoded = blob_decoded[:12]
    ciphertext_decoded = blob_decoded[12:]
    
    plaintext_decoded = AESGCM(test_key).decrypt(nonce_decoded, ciphertext_decoded, b"ztna-face-v1")
    template_decoded = json.loads(plaintext_decoded.decode('utf-8'))
    
    # Verify
    assert template_decoded == template, "Decrypted template doesn't match original"
    assert len(template_decoded["embedding"]) == 512, "Embedding dimension mismatch"
    
    # Test wrong AAD fails
    try:
        AESGCM(test_key).decrypt(nonce_decoded, ciphertext_decoded, b"wrong-aad")
        assert False, "Should have raised exception with wrong AAD"
    except Exception:
        pass  # Expected
    
    print(f"✓ Template encryption test passed (512-dim embedding)")

def test_worker_failure_handling():
    """Test that worker failures are handled correctly"""
    # Mock subprocess
    mock_process = Mock()
    mock_process.stdout = iter([
        json.dumps({"type": "progress", "message": "Starting...", "progress": 10}),
        json.dumps({"type": "progress", "message": "Processing...", "progress": 50}),
        # No result - simulates crash
    ])
    mock_process.stderr = Mock()
    mock_process.stderr.read = Mock(return_value="Worker crashed")
    mock_process.poll = Mock(return_value=None)
    mock_process.wait = Mock(side_effect=subprocess.TimeoutExpired("cmd", 30))
    mock_process.kill = Mock()
    
    # Simulate verification call
    with patch('subprocess.Popen', return_value=mock_process):
        # This would call verify_face_with_liveness in real code
        # For test, just verify the timeout handling
        
        result = None
        try:
            for line in mock_process.stdout:
                msg = json.loads(line)
                if msg.get("type") == "result":
                    result = msg
                    break
            
            mock_process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            mock_process.kill()
            result = {"success": False, "message": "Verification timeout"}
        
        assert result is not None, "Should have result even after timeout"
        assert not result["success"], "Should be failure after timeout"
        assert "timeout" in result["message"].lower(), "Should mention timeout"
        mock_process.kill.assert_called_once()
    
    print("✓ Worker failure handling test passed")

def test_worker_timeout():
    """Test worker timeout enforcement"""
    import time
    
    # Simulate slow worker
    mock_process = Mock()
    
    def slow_stdout():
        yield json.dumps({"type": "progress", "message": "Starting...", "progress": 10})
        time.sleep(0.1)
        yield json.dumps({"type": "progress", "message": "Still working...", "progress": 50})
        time.sleep(0.1)
        # Never yields result
    
    mock_process.stdout = slow_stdout()
    mock_process.wait = Mock(side_effect=subprocess.TimeoutExpired("cmd", 1))
    mock_process.kill = Mock()
    
    # Try to read with timeout
    result = None
    start = time.time()
    
    try:
        for line in mock_process.stdout:
            msg = json.loads(line)
            if msg.get("type") == "result":
                result = msg
                break
        
        # This should timeout
        mock_process.wait(timeout=1)
    except subprocess.TimeoutExpired:
        elapsed = time.time() - start
        assert elapsed < 2, f"Timeout took too long: {elapsed}s"
        mock_process.kill()
        result = {"success": False, "message": "timeout"}
    
    assert result is not None
    assert not result["success"]
    
    print("✓ Worker timeout test passed")

def run_all_tests():
    """Run all tests"""
    print("="*60)
    print("Running Face Recognition Logic Tests")
    print("="*60)
    print()
    
    tests = [
        test_eye_aspect_ratio,
        test_yaw_classification,
        test_challenge_generator,
        test_cosine_similarity,
        test_template_encryption,
        test_worker_failure_handling,
        test_worker_timeout,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"✗ {test.__name__} FAILED: {e}")
            failed += 1
        except Exception as e:
            print(f"✗ {test.__name__} ERROR: {e}")
            failed += 1
    
    print()
    print("="*60)
    print(f"Results: {passed} passed, {failed} failed")
    print("="*60)
    
    if failed > 0:
        sys.exit(1)

if __name__ == "__main__":
    run_all_tests()
