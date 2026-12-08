# from pathlib import Path

# # Все адреса считаются от старта программы 0x200.
# # 200: VA = 0xB3
# # 202: V0 = popcount(VA)     это 80A9, то есть 8XY9 при X=0, Y=A
# # 204: I  = шрифт символа V0
# # 206: V1 = x, V2 = y, D125 рисует 5 строк
# # Дальше то же для 0xFF (цифра 8) и 0x00 (цифра 0).
# # 220: прыжок на себя, чтобы экран не затёрся.
# PROGRAM = """
# 6A B3
# 80 A9
# F0 29
# 61 00
# 62 00
# D1 25
# 6A FF
# 80 A9
# F0 29
# 61 08
# D1 25
# 6A 00
# 80 A9
# F0 29
# 61 10
# D1 25
# 12 20
# """

# data = bytes.fromhex(PROGRAM)
# Path("popcount_test.ch8").write_bytes(data)
# print(f"wrote {len(data)} bytes")


import sys
print(sys.executable)