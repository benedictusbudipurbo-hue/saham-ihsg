"""Keadaan pasar biasa / tegang, DIKUNCI 24 Des 2026 (PROTOKOL_anomali.txt A2): gejolak IHSG 20 hari termasuk 20% tertinggi dari 750 hari
sebelumnya, atau IHSG >= 15% di bawah puncak tutup 250 hari. Bisa diketahui pada hari itu juga."""
import math


def rinci(c, i):
    """(tegang, gejolak harian %, batas %, jarak dari puncak %) untuk hari ke-i"""
    def g(j): return math.sqrt(sum(math.log(c[z] / c[z - 1]) ** 2 for z in range(j - 19, j + 1)) / 20)
    L = sorted(g(j) for j in range(max(20, i - 750), i)); x = g(i); b = L[int(.8 * len(L))]; d = c[i] / max(c[max(0, i - 249):i + 1]) - 1
    return x >= b or d <= -.15, 100 * x, 100 * b, 100 * d
