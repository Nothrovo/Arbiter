export const ABOUT_PILLARS = [
  {
    id: 'airgapped',
    icon: 'shield',
    title: 'Airgapped & Zero-Cloud',
    description:
      'Asset, font, dan logika antarmuka disajikan lokal tanpa CDN, telemetri pihak ketiga, atau fetch eksternal dari browser.',
  },
  {
    id: 'dedup',
    icon: 'plus',
    title: 'Deduplikasi SHA-256',
    description:
      'Setiap event mentah di-fingerprint untuk mencegah alert duplikat masuk antrean saat impor ulang maupun pull berkala.',
  },
  {
    id: 'isolation',
    icon: 'cases',
    title: 'Isolasi Single-Tenant',
    description:
      'Scope tenant dipertahankan di hash URL; kasus insiden mengunci satu tenant agar bukti lintas lingkungan tidak tercampur.',
  },
  {
    id: 'deliverables',
    icon: 'report',
    title: '5 Jalur Deliverable',
    description:
      'Mendukung keluaran CSV, JSON, Markdown, HTML, dan PDF/Print dengan opsi penyamaran serta pratinjau wajib sebelum unduh.',
  },
];

export const ABOUT_STAGES = [
  {
    id: 'intake',
    short: '1. Intake Telemetri',
    title: 'Intake Telemetri & Deduplikasi Awal',
    description:
      'Terima alert Wazuh melalui Ambil Alert, Impor file/teks, atau pemantauan Realtime. Parser mengekstrak field penting (dissector), memisahkan event role=response, lalu menerapkan fingerprint SHA-256 sebelum masuk antrean triase.',
    routes: ['pull', 'imports', 'realtime'],
  },
  {
    id: 'triage',
    short: '2. Triase Antrean',
    title: 'Triase Antrean, Lock TP & Seleksi Batch',
    description:
      'Periksa alert dengan filter URL-persisten, batas harian 17:00 WIB, penanda lock_tp agar temuan True Positive terkonfirmasi tidak tertimpa, serta seleksi multi-baris menggunakan Shift + Click.',
    routes: ['triage', 'flags'],
  },
  {
    id: 'incidents',
    short: '3. Investigasi Insiden',
    title: 'Editor Insiden Single-Tenant',
    description:
      'Kelompokkan bukti terkait ke dalam satu kasus terkunci per tenant. Pisahkan status review per alert dari status penyelesaian kasus agar pelacakan SLA dan kronologi tetap transparan.',
    routes: ['incidents'],
  },
  {
    id: 'reports',
    short: '4. Ekspor & Redaksi',
    title: '5 Jalur Deliverable & Penyamaran Terverifikasi',
    description:
      'Susun paket keluaran dengan pratinjau wajib sebelum unduh atau salin. Aktifkan mode penyamaran untuk melakukan defang indikator dan selalu tinjau ulang sebelum dibagikan ke pihak eksternal.',
    routes: ['reports', 'audit'],
  },
  {
    id: 'system',
    short: '5. Analitik & Sistem',
    title: 'Pivot Analitik, Referensi Query & Pemeliharaan Admin',
    description:
      'Tinjau distribusi rule dan beban reviewer pada batas waktu konsisten, salin rumus query Wazuh siap pakai, dan jalankan pemeliharaan database dengan gerbang dry-run preview khusus Admin.',
    routes: ['stats', 'monitoring', 'wazuh-queries', 'error-codes', 'database', 'settings'],
  },
];

export const MOCK_TRIAGE_ROWS = [
  {
    id: 'A-101',
    rule: 'Multiple web auth failures',
    ip: '198.51.100.42',
    level: 12,
    intel: 'Belum ada cache',
    lockTp: true,
  },
  {
    id: 'A-102',
    rule: 'Suspicious URI path traversal',
    ip: '203.0.113.15',
    level: 15,
    intel: 'Tidak ada deteksi',
    lockTp: false,
  },
  {
    id: 'A-103',
    rule: 'Repeated 404 scanning burst',
    ip: '192.0.2.88',
    level: 8,
    intel: 'Belum ada cache',
    lockTp: false,
  },
];

export const ABOUT_GROUPS = [
  'Semua',
  'Investigasi',
  'Analitik',
  'Telemetri',
  'Referensi',
  'Sistem',
];

export const ABOUT_FEATURES = [
  {
    group: 'Investigasi',
    page: 'triage',
    title: 'Triage',
    description: 'Antrean alert utama dengan seleksi batch Shift+Click, lock_tp, dan filter URL.',
  },
  {
    group: 'Investigasi',
    page: 'flags',
    title: 'Flag & Rule Tuning',
    description: 'Tandai pola berisik dan kelola penyesuaian rule lintas tenant.',
  },
  {
    group: 'Investigasi',
    page: 'incidents',
    title: 'Insiden',
    description: 'Editor kasus single-tenant untuk bukti, kronologi, dan rekomendasi.',
  },
  {
    group: 'Analitik',
    page: 'stats',
    title: 'Statistik',
    description: 'Pivot metrik severity, rule, dan tren alert per tenant.',
  },
  {
    group: 'Analitik',
    page: 'monitoring',
    title: 'User Review',
    description: 'Pantau distribusi beban kerja dan konsistensi tinjauan analis.',
  },
  {
    group: 'Analitik',
    page: 'audit',
    title: 'Audit Laporan',
    description: 'Jejak riwayat paket ekspor, redaksi, dan distribusi laporan.',
  },
  {
    group: 'Telemetri',
    page: 'realtime',
    title: 'Realtime',
    description: 'Pemantauan periodik alert masuk sesuai interval konfigurasi.',
  },
  {
    group: 'Telemetri',
    page: 'pull',
    title: 'Ambil Alert',
    description: 'Penarikan data langsung dari Wazuh dengan indikator progres server.',
  },
  {
    group: 'Telemetri',
    page: 'imports',
    title: 'Impor',
    description: 'Unggah file atau tempel log mentah dengan validasi & deduplikasi SHA-256.',
  },
  {
    group: 'Telemetri',
    page: 'reports',
    title: 'Laporan',
    description: 'Susun 5 format deliverable dengan pratinjau wajib dan mode penyamaran.',
  },
  {
    group: 'Referensi',
    page: 'wazuh-queries',
    title: 'Rumus Query',
    description: 'Pustaka pola pencarian Wazuh untuk mempercepat investigasi.',
  },
  {
    group: 'Referensi',
    page: 'error-codes',
    title: 'Kamus Kode',
    description: 'Referensi kode status dan error HTTP/sistem saat analisis log.',
  },
  {
    group: 'Sistem',
    page: 'database',
    title: 'Database',
    description: 'Inspeksi metadata dan maintenance dengan gerbang dry-run preview.',
    admin: true,
  },
  {
    group: 'Sistem',
    page: 'settings',
    title: 'Pengaturan',
    description: 'Konfigurasi koneksi, interval realtime, tema, dan akun lokal.',
    admin: true,
  },
];

export const SEVERITY_LEVELS = [
  { key: 'critical', label: 'Critical', range: 'Level 15+' },
  { key: 'high', label: 'High', range: 'Level 12–14' },
  { key: 'medium', label: 'Medium', range: 'Level 7–11' },
  { key: 'low', label: 'Low', range: 'Level 0–6' },
];

export const FORENSIC_POLICIES = [
  {
    title: 'Label Intelijen Tanpa Klaim Negatif Absolut',
    detail:
      'Ketidakhadiran sinyal direkam sebagai Belum ada cache atau Tidak ada deteksi — bukan jaminan bahwa indikator bebas risiko.',
    highlight: 'Belum ada cache / Tidak ada deteksi',
  },
  {
    title: 'Tinjauan Redaksi Sebelum Distribusi',
    detail:
      'Paket ekspor bertanda Versi tersamarkan—tinjau sebelum dibagikan wajib diverifikasi ulang oleh analis sebelum dikirim ke pihak luar.',
    highlight: 'Versi tersamarkan—tinjau sebelum dibagikan',
  },
  {
    title: 'Batas Harian Operasional 17:00 WIB',
    detail:
      'Cut-off shift dan agregasi laporan harian mengikuti batas 17:00 WIB agar ringkasan lintas analis tetap konsisten.',
    highlight: '17:00 WIB',
  },
  {
    title: 'Guardrail Single-Tenant',
    detail:
      'Satu kasus insiden hanya boleh menampung alert dari tenant yang sama (tenant-lab); pergantian scope memicu konfirmasi jika ada seleksi aktif.',
    highlight: 'tenant-lab',
  },
];

export const ANALYST_SHORTCUTS = [
  {
    title: 'Seleksi Rentang Batch',
    description:
      'Tandai beberapa alert berurutan sekaligus untuk review massal atau pembuatan insiden.',
    key: 'Shift + Click',
  },
  {
    title: 'Seleksi Berbasis Set',
    description:
      'Pilihan alert tersimpan lintas paginasi dan perubahan filter dalam satu tenant scope yang sama.',
    key: 'Set<id>',
  },
  {
    title: 'Preset Filter Cepat',
    description:
      'Kombinasi rule, severity, dan tenant tersimpan langsung di parameter hash URL agar mudah dibagikan.',
    key: '?filters=...',
  },
  {
    title: 'Pemisahan role=response',
    description:
      'Log active response dipisahkan dari event pemicu awal sehingga hitungan insiden tetap akurat.',
    key: 'role=response',
  },
];

export function filterFeatures(features = ABOUT_FEATURES, { group = 'Semua', query = '' } = {}) {
  const q = String(query || '').trim().toLowerCase();
  return features.filter(item => {
    const inGroup = group === 'Semua' || item.group === group;
    if (!inGroup) return false;
    if (!q) return true;
    return (
      item.title.toLowerCase().includes(q) ||
      item.description.toLowerCase().includes(q) ||
      item.page.toLowerCase().includes(q) ||
      item.group.toLowerCase().includes(q)
    );
  });
}
