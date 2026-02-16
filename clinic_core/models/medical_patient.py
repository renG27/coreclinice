from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import date

class MedicalPatient(models.Model):
    _name = 'medical.patient'
    _description = 'Data Profil Pasien (Clinical Entity)'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'full_name'
    _order = 'create_date desc'

    # --- IDENTITAS UTAMA ---
    
    # 1. MRN (Tetap Wajib & Auto)
    mrn = fields.Char(string="No. RM", required=True, copy=False, readonly=True, default='New', index=True)
    
    # 2. Identitas Sipil (UPDATE: JADI OPTIONAL)
    # Hapus required=True agar User bisa daftar cepat
    nik = fields.Char(string="NIK (KTP/KIA)", required=False, tracking=True, copy=False, index=True)
    ihs_number = fields.Char(string="ID SATUSEHAT (IHS)", readonly=True)
    
    full_name = fields.Char(string="Nama Lengkap", required=True, tracking=True)
    gender = fields.Selection([
        ('male', 'Laki-laki'),
        ('female', 'Perempuan')
    ], string="Jenis Kelamin", required=True, tracking=True)

    # --- KONTAK & RELASI (FAMILY ACCOUNT) ---
    phone = fields.Char(string="No. HP (WA)", help="Nomor untuk notifikasi WhatsApp")
    email = fields.Char(string="Email")
    
    # Guardian: Akun User Induk
    guardian_partner_id = fields.Many2one(
        'res.partner', 
        string="Penanggung Jawab (Akun)", 
        required=True,
        default=lambda self: self.env.user.partner_id, # Auto isi dengan user yg login
        help="Akun user yang bertanggung jawab atas pasien ini"
    )

    # Hubungan dengan Pemilik Akun (NEW)
    relationship = fields.Selection([
        ('self', 'Diri Sendiri'),
        ('spouse', 'Suami/Istri'),
        ('child', 'Anak'),
        ('parent', 'Orang Tua'),
        ('other', 'Lainnya')
    ], string="Hubungan", default='self', required=True)

    # --- STATUS DATA (LOGIC LAZY REGISTRATION) ---
    is_verified = fields.Boolean(string="Terverifikasi Admin", default=False, tracking=True)
    street = fields.Char(string="Alamat", tracking=True)
    city = fields.Char(string="Kota/Kabupaten")
    is_data_complete = fields.Boolean(string="Data Lengkap?", compute='_compute_completeness', store=True)

    # --- UMUR & LAHIR ---
    date_of_birth = fields.Date(string="Tanggal Lahir", required=True, tracking=True)
    age_year = fields.Integer(string="Umur (Tahun)", compute='_compute_age', store=True)
    age_month = fields.Integer(string="Umur (Bulan)", compute='_compute_age', store=True)
    age_display = fields.Char(string="Usia Saat Ini", compute='_compute_age')

    @api.depends('date_of_birth')
    def _compute_age(self):
        today = date.today()
        for rec in self:
            if rec.date_of_birth:
                born = rec.date_of_birth
                years = today.year - born.year
                is_before_birthday = (today.month, today.day) < (born.month, born.day)
                if is_before_birthday:
                    years -= 1
                
                if is_before_birthday:
                    months = (12 + today.month - born.month) - 1
                else:
                    months = today.month - born.month

                rec.age_year = years
                rec.age_month = months
                
                if years > 0:
                    rec.age_display = f"{years} Thn {months} Bln"
                else:
                    rec.age_display = f"{months} Bln"
            else:
                rec.age_year = 0
                rec.age_month = 0
                rec.age_display = "N/A"

    # --- LOGIC SEQUENCE ---
    @api.model
    def create(self, vals):
        if vals.get('mrn', 'New') == 'New':
            vals['mrn'] = self.env['ir.sequence'].next_by_code('medical.patient.mrn') or 'New'
        return super(MedicalPatient, self).create(vals)

    # --- LOGIC COMPLETENESS (GATEKEEPER) ---
    @api.depends('nik', 'full_name', 'date_of_birth', 'gender', 'street')
    def _compute_completeness(self):
        for rec in self:
            # Dianggap lengkap jika NIK sudah diisi (Syarat minimal medis/asuransi)
            # Nanti bisa ditambah logic Alamat jika sudah ada field alamat
            if rec.nik and rec.street:
                rec.is_data_complete = True
            else:
                rec.is_data_complete = False

    # --- AUDIT & VALIDASI (UPDATED) ---
    @api.constrains('nik')
    def _check_unique_nik(self):
        for rec in self:
            # Hanya cek unik JIKA NIK DIISI. Kalau kosong (False), abaikan.
            if rec.nik and self.search_count([('nik', '=', rec.nik), ('id', '!=', rec.id)]) > 0:
                raise ValidationError(f"NIK {rec.nik} sudah terdaftar di pasien lain!")

    @api.model
    def name_search(self, name, args=None, operator='ilike', limit=100):
        args = args or []
        domain = []
        if name:
            domain = ['|', '|', 
                      ('full_name', operator, name), 
                      ('mrn', operator, name),
                      ('nik', operator, name)]
        return self.search(domain + args, limit=limit).name_get()