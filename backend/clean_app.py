import os

file_path = r'd:\AarogyaAI\backend\app.py'

with open(file_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Lines to remove: 910 to 1026 (1-based)
# Index: 909 to 1026 (exclusive of 1026? No, inclusive 1026 means index 1025)
# slice: [909:1026] removes lines 910..1026.
# Let's verify start and end content.

start_idx = 909
end_idx = 1026

print(f"Line {start_idx+1}: {lines[start_idx].strip()}")
print(f"Line {end_idx}: {lines[end_idx-1].strip()}")
print(f"Line {end_idx+1}: {lines[end_idx].strip()}")

# Expected:
# Line 910: # =====================================================
# Line 1026: (Empty)
# Line 1027: # ===================================================== (New block)

if "NOTIFICATION ENDPOINTS" in lines[start_idx+1]: # Line 911
    print("Found unique start marker")
else:
    print("WARNING: Start marker mismatch")

if "NOTIFICATION SYSTEM" in lines[end_idx+1]: # Line 1028
    print("Found unique end marker neighbor")
else:
    print("WARNING: End marker mismatch")

# Remove
new_lines = lines[:start_idx] + lines[end_idx:]

with open(file_path, 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print("Updated app.py")
