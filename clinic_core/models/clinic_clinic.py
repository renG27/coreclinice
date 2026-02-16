from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

class ClinicClinic(models.Model):
    _name = 'clinic.clinic'
    _description = 'Master Data Klinik (Single Tenant)'
    _inherit = ['mail.thread', 'mail.activity.mixin'] # Fitur Chat & Log Audit bawaan Odoo

    # --- Identitas Utama ---
    name = fields.Char(string="Nama Klinik", required=True, tracking=True)
    
    # Kode ini yang menghubungkan Odoo dengan SATUSEHAT
    kode_sarana = fields.Char(
        string="Kode Fasyankes (Kemenkes)", 
        required=True, 
        help="Contoh: 103... (Klinik) atau 104... (RS). Lihat di sertifikat izin operasional.",
        tracking=True
    )
    
    kode_satusehat = fields.Char(
        string="Organization ID (SATUSEHAT)",
        help="10 Digit ID Organisasi dari Platform SATUSEHAT (misal: 1000201991)",
        tracking=True
    )

    # --- Lokasi & Kontak (Otomatis terisi dari Sync) ---
    street = fields.Char(string="Alamat Lengkap", tracking=True)
    city = fields.Char(string="Kota/Kabupaten")
    state_code = fields.Char(string="Kode Provinsi (BPS/Dagri)")
    
    # Koordinat Peta (PENTING untuk fitur 'Cari Faskes Terdekat' di sisi SATUSEHAT)
    latitude = fields.Char(string="Latitude", readonly=False)
    longitude = fields.Char(string="Longitude", readonly=False)
    checkin_radius = fields.Integer(
        string="Radius Check-in (Meter)", 
        default=50, 
        help="Radius jarak maksimal pasien untuk check-in otomatis via GPS."
    )
    
    # --- Konfigurasi Pelayanan (PENTING untuk Estimasi Antrian) ---
    default_service_duration = fields.Integer(
        string="Rata-rata Layanan Default (Menit)", 
        default=15,
        help="Durasi standar per pasien jika sistem belum memiliki riwayat pelayanan."
    )

    phone = fields.Char(string="Telepon")
    email = fields.Char(string="Email")
    
    # --- Status ---
    active = fields.Boolean(default=True)
    is_synced = fields.Boolean(string="Terverifikasi SATUSEHAT", default=False, readonly=True)

    # --- LOGIC SYNC MSI ---
    def action_sync_from_satusehat(self):
        """
        Menarik data detail fasyankes dari API MSI berdasarkan Kode Sarana.
        Dokumentasi MSI Hal 27: GET /masterdata/v1/mastersaranaindex/mastersarana
        """
        self.ensure_one()
        if not self.kode_sarana:
            raise UserError("Mohon isi Kode Fasyankes terlebih dahulu sebelum sinkronisasi.")

        # Panggil Connector
        connector = self.env['satusehat.connector']
        endpoint = "/masterdata/v1/mastersaranaindex/mastersarana"
        
        # Parameter Filter (Sesuai Doc Hal 28)
        params = {
            'kode_sarana': self.kode_sarana,
            'status_aktif': 'true' # Hanya ambil yang aktif
        }

        try:
            # Request ke API
            response_data = connector._api_request('GET', endpoint, params=params)
            
            # Cek hasil (Response Structure Hal 30)
            data_list = response_data.get('data', [])
            
            if not data_list:
                raise UserError(f"Data tidak ditemukan di SATUSEHAT untuk Kode Sarana: {self.kode_sarana}")
            
            # Ambil data pertama (harusnya unik)
            faskes_data = data_list[0]
            
            # Update Field Odoo dengan Data Kemenkes
            vals = {
                'name': faskes_data.get('nama'),
                'kode_satusehat': faskes_data.get('kode_satusehat'), # Auto-fill Org ID
                'street': faskes_data.get('alamat'),
                'latitude': faskes_data.get('latitude'),
                'longitude': faskes_data.get('longitude'),
                'phone': faskes_data.get('telp'),
                'email': faskes_data.get('email'),
                'is_synced': True
            }
            
            # Mapping Kota (Optional, simplifikasi string dulu)
            if faskes_data.get('kabkota'):
                vals['city'] = faskes_data['kabkota'].get('nama')
            
            self.write(vals)
            
            # Beri notifikasi sukses (Toast message)
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Sinkronisasi Berhasil',
                    'message': f"Data Klinik {self.name} telah diperbarui dari SATUSEHAT.",
                    'type': 'success',
                    'sticky': False,
                }
            }

        except Exception as e:
            raise UserError(f"Gagal Sync: {str(e)}")

    # --- Constraint ---
    @api.constrains('kode_sarana')
    def _check_kode_sarana_unique(self):
        # Pastikan tidak ada duplikasi kode sarana di database (untuk multi-clinic future proofing)
        for record in self:
            if self.search_count([('kode_sarana', '=', record.kode_sarana), ('id', '!=', record.id)]) > 0:
                raise ValidationError("Kode Sarana ini sudah terdaftar di sistem.")