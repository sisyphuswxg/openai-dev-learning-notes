"""动手练习 2（离线）：估算 500 次裁剪（3053 -> 400 输入 Token）节省的 Token 与费用。"""

FULL_HIGH_TOKENS = 3053
CROP_HIGH_TOKENS = 400
RUNS = 500
PRICE_PER_MILLION_INPUT_USD = 0.75


def main() -> None:
    saved_per_run = FULL_HIGH_TOKENS - CROP_HIGH_TOKENS
    saved_tokens = saved_per_run * RUNS
    saved_usd = saved_tokens * PRICE_PER_MILLION_INPUT_USD / 1_000_000

    print(f"单次裁剪节省输入 Token: {FULL_HIGH_TOKENS} - {CROP_HIGH_TOKENS} = {saved_per_run}")
    print(f"{RUNS} 次累计节省输入 Token: {saved_tokens:,}")
    print(f"按每百万输入 ${PRICE_PER_MILLION_INPUT_USD} 估算，约省: ${saved_usd:.6f}")

    assert saved_tokens == 1_326_500
    assert f"${saved_usd:.6f}" == "$0.994875"
    print("核对通过（前提：单价、每次输入量与输出差额不变，忽略本地裁剪开销）。")


if __name__ == "__main__":
    main()
