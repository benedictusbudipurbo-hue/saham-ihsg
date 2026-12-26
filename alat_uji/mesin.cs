// PROTOKOL_mesin.txt. csc /o+ /platform:x64 mesin.cs ; mesin.exe <luar.tsv> luar   |   mesin.exe <luar.tsv> indo <indo.tsv> <bei.tsv>
using System; using System.Collections.Generic; using System.Globalization; using System.IO; using System.Linq; using System.Threading.Tasks;
class Mesin {
    const int NF = 29, NB = 32, HZ = 60; static readonly CultureInfo IV = CultureInfo.InvariantCulture;
    static readonly string[] NAMA = "naik5 naik20 naik60 naik120 naik250 naik250tanpa20 dekatPuncak250 dekatPuncak750 dariDasar250 umurPuncak gejolak20 gejolak60 gejolak250 gejolak20/250 naikMaks20 turunMaks20 hariNaik60 kemencengan60 nilai20/250 nilai5/60 besarNilai amihud60 hariDiam60 jarakMA50 jarakMA200 MA50/MA200 pasar>MA200 pasar60 gejolakPasar".Split(' ');
    class Saham { public string k, m; public int[] t; public double[] c, v; }
    class Contoh { public double[] f = new double[NF]; public byte[] b = new byte[NF]; public string m, k; public int tgl, selesai; public double y, r; public double h; public double p; }
    static List<Saham> Baca(string p) {
        var L = new List<Saham>(); using (var f = new StreamReader(p)) { string s; while ((s = f.ReadLine()) != null) { var a = s.Split('\t'); int n = int.Parse(a[2]); var x = new Saham { k = a[0].Substring(1), m = a[1], t = new int[n], c = new double[n], v = new double[n] };
            for (int i = 0; i < n; i++) { a = f.ReadLine().Split('\t'); x.t[i] = int.Parse(a[0]); x.c[i] = double.Parse(a[1], IV); x.v[i] = double.Parse(a[2], IV); } L.Add(x); } } return L; }
    static double Std(double[] r, int a, int b) { double m = 0, s = 0; int n = b - a; for (int i = a; i < b; i++) m += r[i]; m /= n; for (int i = a; i < b; i++) s += (r[i] - m) * (r[i] - m); return Math.Sqrt(s / n); }
    static double Rata(double[] x, int a, int b) { double s = 0; for (int i = a; i < b; i++) s += x[i]; return s / (b - a); }
    static List<Contoh> Bangun(List<Saham> S) {
        var hasil = new List<Contoh>();
        foreach (var g in S.GroupBy(x => x.m)) {
            var hit = new Dictionary<int, int>(); foreach (var s in g) for (int i = 0; i < s.t.Length; i++) if (s.v[i] > 0) { int z; hit.TryGetValue(s.t[i], out z); hit[s.t[i]] = z + 1; }
            var K = hit.Where(z => z.Value >= 10).Select(z => z.Key).OrderBy(z => z).ToArray(); int nk = K.Length; if (nk < 400) continue;
            var per = new List<Contoh>[nk]; bool id = g.Key == "ID"; var jr = new double[nk]; var jn = new int[nk]; var kunci = new object();
            Parallel.ForEach(g, new ParallelOptions { MaxDegreeOfParallelism = 3 }, s => {
                int n = s.t.Length; if (n < 330) return; var c = s.c; var v = s.v; var r = new double[n]; var w = new double[n]; var bk = new int[n + 1]; var ad = new int[n + 1];
                for (int i = 0; i < n; i++) { r[i] = i > 0 ? c[i] / c[i - 1] - 1 : 0; w[i] = c[i] * v[i]; bk[i + 1] = bk[i] + ((r[i] < -.6 || r[i] > 1.5) ? 1 : 0); ad[i + 1] = ad[i] + (v[i] > 0 ? 1 : 0); }
                var lok = new List<Tuple<int, Contoh>>(); var lr = new List<Tuple<int, double>>();
                for (int i = 60; i < n; i++) if (v[i] > 0 && ad[i + 1] - ad[i - 59] >= 45) { int q = Array.BinarySearch(K, s.t[i]); if (q >= 0) lr.Add(Tuple.Create(q, Math.Max(-.35, Math.Min(.35, r[i])))); }
                for (int q = 260; q < nk; q += 20) {
                    int i = Array.BinarySearch(s.t, K[q]); if (i < 0) i = ~i - 1; if (i < 255 || s.t[i] < K[q - 3]) continue; if (ad[i + 1] - ad[i - 59] < 45 || bk[i + 1] != bk[i - 249]) continue;
                    if (id) { var z = new double[60]; Array.Copy(w, i - 59, z, 0, 60); Array.Sort(z); if ((z[29] + z[30]) / 2 < 1e9) continue; }
                    var e = new Contoh { m = s.m, k = s.k, tgl = K[q], r = double.NaN, h = double.NaN }; var f = e.f; double x = c[i];
                    f[0] = x / c[i - 5] - 1; f[1] = x / c[i - 20] - 1; f[2] = x / c[i - 60] - 1; f[3] = x / c[i - 120] - 1; f[4] = x / c[i - 250] - 1; f[5] = c[i - 20] / c[i - 250] - 1;
                    double mx = 0, mn = 1e30, mx7 = 0; int um = 0; for (int j = i - 249; j <= i; j++) { if (c[j] >= mx) { mx = c[j]; um = i - j; } if (c[j] < mn) mn = c[j]; } for (int j = Math.Max(0, i - 749); j <= i; j++) if (c[j] > mx7) mx7 = c[j];
                    f[6] = x / mx; f[7] = x / mx7; f[8] = x / mn; f[9] = um; f[10] = Std(r, i - 19, i + 1); f[11] = Std(r, i - 59, i + 1); f[12] = Std(r, i - 249, i + 1); f[13] = f[12] > 0 ? f[10] / f[12] : 1;
                    double a = -9, b = 9; for (int j = i - 19; j <= i; j++) { if (r[j] > a) a = r[j]; if (r[j] < b) b = r[j]; } f[14] = a; f[15] = b; int up = 0, dm = 0; double m3 = 0, rr = Rata(r, i - 59, i + 1), am = 0; for (int j = i - 59; j <= i; j++) { if (r[j] > 0) up++; if (r[j] == 0) dm++; m3 += Math.Pow(r[j] - rr, 3); if (w[j] > 0) am += Math.Abs(r[j]) / w[j]; }
                    f[16] = up; f[17] = f[11] > 0 ? m3 / 60 / Math.Pow(f[11], 3) : 0; double w250 = Rata(w, i - 249, i + 1), w60 = Rata(w, i - 59, i + 1); f[18] = Rata(w, i - 19, i + 1) / w250; f[19] = Rata(w, i - 4, i + 1) / w60; f[20] = w60; f[21] = am; f[22] = dm;
                    double m50 = Rata(c, i - 49, i + 1), m200 = Rata(c, i - 199, i + 1); f[23] = x / m50; f[24] = x / m200; f[25] = m50 / m200;
                    if (q + 1 + HZ < nk) { int i1 = Cari(s.t, K[q + 1]), i2 = Cari(s.t, K[q + 1 + HZ]); if (s.t[n - 1] >= K[q + 1 + HZ] && bk[i2 + 1] == bk[i1 + 1]) { e.h = Math.Max(-1, Math.Min(1.5, c[i2] / c[i1] - 1)); e.selesai = K[q + 1 + HZ]; } }
                    lok.Add(Tuple.Create(q, e));
                }
                lock (kunci) { foreach (var z in lok) { if (per[z.Item1] == null) per[z.Item1] = new List<Contoh>(); per[z.Item1].Add(z.Item2); } foreach (var z in lr) { jr[z.Item1] += z.Item2; jn[z.Item1]++; } }
            });
            var pr = new double[nk]; for (int i = 0; i < nk; i++) pr[i] = jn[i] > 0 ? jr[i] / jn[i] : 0;
            for (int q = 0; q < nk; q++) { var L = per[q]; if (L == null || L.Count < 20) continue; L.Sort((a, b) => string.CompareOrdinal(a.k, b.k)); int n = L.Count;
                double br = L.Average(e => e.f[24] > 1 ? 1.0 : 0), pp = 1; for (int j = q - 59; j <= q; j++) pp *= 1 + pr[j]; double ps = Std(pr, q - 59, q + 1);
                for (int j = 0; j < 26; j++) { var x = L.Select(e => e.f[j]).ToArray(); var rk = Peringkat(x); for (int i = 0; i < n; i++) L[i].f[j] = rk[i]; }
                foreach (var e in L) { e.f[26] = br; e.f[27] = Math.Max(0, Math.Min(.999, (pp - 1) + .5)); e.f[28] = Math.Min(.999, ps * 25); for (int j = 0; j < NF; j++) e.b[j] = (byte)Math.Min(NB - 1, (int)(e.f[j] * NB)); }
                var A = L.Where(e => !double.IsNaN(e.h)).ToList(); if (A.Count >= 20) { var rk = Peringkat(A.Select(e => e.h).ToArray()); double mean = A.Average(e => e.h); for (int i = 0; i < A.Count; i++) { A[i].y = rk[i] - .5; A[i].r = A[i].h - mean; } }
                hasil.AddRange(A.Count >= 20 ? A : new List<Contoh>()); }
        }
        return hasil; }
    static int Cari(int[] t, int d) { int i = Array.BinarySearch(t, d); return i < 0 ? ~i - 1 : i; }
    static double[] Peringkat(double[] x) { int n = x.Length; var ix = Enumerable.Range(0, n).ToArray(); var y = (double[])x.Clone(); Array.Sort(y, ix); var r = new double[n]; for (int i = 0; i < n;) { int j = i; while (j + 1 < n && y[j + 1] == y[i]) j++; for (int q = i; q <= j; q++) r[ix[q]] = ((i + j) / 2.0 + .5) / n; i = j + 1; } return r; }
    class Model { public int[][] f = new int[120][], b = new int[120][]; public double[][] w = new double[120][]; }
    static Model Latih(List<Contoh> L, double[] guna) {
        int n = L.Count; var X = new byte[NF][]; for (int j = 0; j < NF; j++) { X[j] = new byte[n]; for (int i = 0; i < n; i++) X[j][i] = L[i].b[j]; } var sisa = L.Select(e => e.y).ToArray(); var rnd = new Random(7); var M = new Model(); var nd = new int[n];
        for (int p = 0; p < 120; p++) {
            var idx = new List<int>(n / 2 + 1000); for (int i = 0; i < n; i++) if (rnd.Next(2) == 0) idx.Add(i); var ix = idx.ToArray(); Array.Clear(nd, 0, n); var tf = new int[15]; var tb = new int[15]; for (int i = 0; i < 15; i++) tf[i] = -1; var val = new double[31]; var jum = new double[31]; var cnt = new int[31];
            foreach (int i in ix) { jum[0] += sisa[i]; cnt[0]++; } val[0] = jum[0] / Math.Max(1, cnt[0]);
            for (int lv = 0; lv < 4; lv++) { int dari = (1 << lv) - 1, ban = 1 << lv; var bg = new double[ban]; var bf = new int[ban]; var bb = new int[ban]; var bs = new double[ban]; var bc = new int[ban]; for (int z = 0; z < ban; z++) bf[z] = -1;
                var hs = new double[ban * NB]; var hc = new int[ban * NB];
                for (int j = 0; j < NF; j++) { Array.Clear(hs, 0, hs.Length); Array.Clear(hc, 0, hc.Length); var xj = X[j]; foreach (int i in ix) { int z = nd[i] - dari; if (z < 0) continue; z = z * NB + xj[i]; hs[z] += sisa[i]; hc[z]++; }
                    for (int z = 0; z < ban; z++) { int no = dari + z; if (cnt[no] < 1000) continue; double sl = 0; int cl = 0; double bas = jum[no] * jum[no] / cnt[no]; for (int q = 0; q < NB - 1; q++) { sl += hs[z * NB + q]; cl += hc[z * NB + q]; int cr = cnt[no] - cl; if (cl < 500 || cr < 500) continue; double sr = jum[no] - sl, gn = sl * sl / cl + sr * sr / cr - bas; if (gn > bg[z]) { bg[z] = gn; bf[z] = j; bb[z] = q; bs[z] = sl; bc[z] = cl; } } } }
                for (int z = 0; z < ban; z++) { int no = dari + z; if (bf[z] < 0) continue; tf[no] = bf[z]; tb[no] = bb[z]; int a = 2 * no + 1; jum[a] = bs[z]; cnt[a] = bc[z]; jum[a + 1] = jum[no] - bs[z]; cnt[a + 1] = cnt[no] - bc[z]; val[a] = jum[a] / cnt[a]; val[a + 1] = jum[a + 1] / cnt[a + 1]; if (guna != null) guna[bf[z]] += bg[z]; }
                foreach (int i in ix) { int no = nd[i]; if (no >= dari && no < 15 && tf[no] >= 0) nd[i] = X[tf[no]][i] <= tb[no] ? 2 * no + 1 : 2 * no + 2; } }
            for (int i = 0; i < 31; i++) val[i] *= .05; M.f[p] = tf; M.b[p] = tb; M.w[p] = val;
            for (int i = 0; i < n; i++) { int no = 0; while (no < 15 && tf[no] >= 0) no = X[tf[no]][i] <= tb[no] ? 2 * no + 1 : 2 * no + 2; sisa[i] -= val[no]; } }
        return M; }
    static double Tebak(Model M, byte[] b) { double s = 0; for (int p = 0; p < 120; p++) { int no = 0; var tf = M.f[p]; while (no < 15 && tf[no] >= 0) no = b[tf[no]] <= M.b[p][no] ? 2 * no + 1 : 2 * no + 2; s += M.w[p][no]; } return s; }
    static double Mean(IEnumerable<double> x) { return x.Any() ? x.Average() : 0; }
    static double TT(List<double> y) { double m = y.Average(), s = Math.Sqrt(y.Sum(v => (v - m) * (v - m)) / (y.Count - 1)); return m / s * Math.Sqrt(y.Count) / 1.7; }
    static void Nilai(string nm, List<Contoh> L, Func<Contoh, double> skor, bool rinci) {
        var Q = new SortedDictionary<int, List<double>>(); var B = new SortedDictionary<string, List<double>>(); int mn = 0, un = 0, tot = 0, uns = 0, sem = 0; var bw = new List<double>(); var med = new List<double>();
        foreach (var g in L.GroupBy(e => e.m + e.tgl)) { var A = g.OrderByDescending(skor).ThenBy(e => e.k, StringComparer.Ordinal).ToList(); int n = A.Count, z = n / 5; if (z < 3) continue; double at = A.Take(z).Average(e => e.r); double md = A.Select(e => e.h).OrderBy(x => x).ElementAt(n / 2);
            bw.Add(A.Skip(n - z).Average(e => e.r)); foreach (var e in A.Take(z)) { tot++; if (e.h > md) mn++; if (e.h > 0) un++; } foreach (var e in A) { sem++; if (e.h > 0) uns++; } int d = A[0].tgl, q = d / 10000 * 4 + (d / 100 % 100 - 1) / 3; List<double> l; if (!Q.TryGetValue(q, out l)) Q[q] = l = new List<double>(); l.Add(at); if (!B.TryGetValue(A[0].m, out l)) B[A[0].m] = l = new List<double>(); l.Add(at); }
        var y = Q.Values.Select(v => v.Average()).ToList(); int k = y.Count / 2; Func<string, bool> mr = m => m == "HK" || m == "KL" || m == "SZ" || m == "TW";
        Console.WriteLine(string.Format(IV, "{0,-22} atas {1:+0.00;-0.00}%/60hr t {2:+0.0;-0.0} paruh {3:+0.00;-0.00}/{4:+0.00;-0.00} bursa {5}/{6} tanpa short {7:+0.00;-0.00} merata {8:+0.00;-0.00} bawah {9:+0.00;-0.00} | menang {10:0.0} untung {11:0.0} (semua {12:0.0}) n {13}", nm, 100 * y.Average(), TT(y), 100 * Mean(y.Take(k)), 100 * Mean(y.Skip(k)), B.Values.Count(v => v.Average() > 0), B.Count, 100 * Mean(B.Where(z => !mr(z.Key)).Select(z => z.Value.Average())), 100 * Mean(B.Where(z => mr(z.Key)).Select(z => z.Value.Average())), 100 * bw.Average(), 100.0 * mn / tot, 100.0 * un / tot, 100.0 * uns / sem, tot));
        if (rinci) { Console.WriteLine("    " + string.Join("  ", B.Select(z => string.Format(IV, "{0} {1:+0.0;-0.0}", z.Key, 100 * z.Value.Average())))); Console.WriteLine("    per tahun " + string.Join(" ", Q.GroupBy(z => z.Key / 4).Select(z => string.Format(IV, "{0}:{1:+0.0;-0.0}", z.Key % 100, 100 * z.SelectMany(q => q.Value).Average())))); } }
    static void Main(string[] a) {
        var sw = System.Diagnostics.Stopwatch.StartNew(); var L = Bangun(Baca(a[0])); Console.WriteLine("contoh luar " + L.Count + " (" + sw.Elapsed.TotalSeconds.ToString("0", IV) + " dtk)"); int[] BL = { 2009, 2012, 2015, 2018, 2021, 2024 }; var guna = new double[NF]; var po = new ParallelOptions { MaxDegreeOfParallelism = 3 };
        if (a[1] == "luar") {
            var tugas = new List<Tuple<string, int>>(); foreach (var m in L.Select(e => e.m).Distinct()) foreach (int th in BL) tugas.Add(Tuple.Create(m, th)); var U = new List<Contoh>();
            Parallel.ForEach(tugas, po, t => { var uji = L.Where(e => e.m == t.Item1 && e.tgl / 10000 >= t.Item2 && e.tgl / 10000 < t.Item2 + 3).ToList(); if (uji.Count == 0) return; var lt = L.Where(e => e.m != t.Item1 && e.selesai < t.Item2 * 10000 + 101).ToList(); if (lt.Count < 5000) return; var M = Latih(lt, null); foreach (var e in uji) e.p = Tebak(M, e.b); lock (U) U.AddRange(uji); });
            Nilai("MESIN", U, e => e.p, true); Nilai("dekat puncak", U, e => e.f[6], true); Nilai("gejolak rendah", U, e => -e.f[12], false);
        } else {
            var MD = new Model[BL.Length]; Parallel.For(0, BL.Length, po, i => { var lt = L.Where(e => e.selesai < BL[i] * 10000 + 101).ToList(); var gu = new double[NF]; MD[i] = Latih(lt, gu); lock (guna) for (int j = 0; j < NF; j++) guna[j] += gu[j]; });
            double jg = guna.Sum(); Console.WriteLine("ciri terpakai: " + string.Join(", ", Enumerable.Range(0, NF).OrderByDescending(j => guna[j]).Take(10).Select(j => NAMA[j] + " " + (100 * guna[j] / jg).ToString("0", IV) + "%")));
            for (int q = 2; q < a.Length; q++) { var I = Bangun(Baca(a[q])).Where(e => e.tgl / 10000 >= 2009).ToList(); foreach (var e in I) e.p = Tebak(MD[Math.Min(BL.Length - 1, (e.tgl / 10000 - 2009) / 3)], e.b); Console.WriteLine("== " + Path.GetFileName(a[q]) + " contoh " + I.Count); Nilai("MESIN", I, e => e.p, true); Nilai("dekat puncak", I, e => e.f[6], true); Nilai("gejolak rendah", I, e => -e.f[12], false); }
        }
        Console.WriteLine(sw.Elapsed.TotalSeconds.ToString("0", IV) + " dtk"); }
}
