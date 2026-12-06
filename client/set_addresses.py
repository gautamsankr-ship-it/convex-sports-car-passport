"""Record the account numbers the REPL returned.

Usage:  python set_addresses.py 134 135 136 137 138 139
(numbers in the order MAKER ROB KIM JIMMY WORKSHOP DEVICE; a leading # is fine)
"""
import sys
from keys import ROLES, load_env, save_env

nums = [a.lstrip("#").strip(",[]") for a in sys.argv[1:]]
nums = [n for n in nums if n]
if len(nums) != len(ROLES):
    sys.exit(f"Give {len(ROLES)} numbers, in the order: {' '.join(ROLES)}")
env = load_env()
for role, n in zip(ROLES, nums):
    env[f"{role}_ADDRESS"] = str(int(n))
save_env(env)
print("Saved:", {r: env[f'{r}_ADDRESS'] for r in ROLES})
