from resource_manager import create_sample_manager

rm = create_sample_manager()

print("Initial Available:", dict(zip(rm.resource_names, rm.available)))
safe, seq = rm.check_safety()
print("Initial Safe:", safe, "| Safe Sequence:", " -> ".join(seq))

print("\n--- Test 1: P1 requests 1 Printer ---")
ok, msg, seq = rm.request_resources("P1", [1, 0, 0])
print(msg)

print("\n--- Test 2: P2 requests 1 Scanner ---")
ok, msg, seq = rm.request_resources("P2", [0, 1, 0])
print(msg)

print("\n--- Test 3: P1 releases 1 Printer ---")
ok, msg = rm.release_resources("P1", [1, 0, 0])
print(msg)