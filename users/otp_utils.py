import random


def generate_otp_code(*, length: int = 6) -> str:
    # leading zeros allowed
    if length <= 0:
        raise ValueError("length must be > 0")
    max_value = 10**length
    code = random.randrange(0, max_value)
    return str(code).zfill(length)

