from odoo import models, fields

class ClinicRoom(models.Model):
    _name = 'clinic.room'
    _description = 'Master Ruangan / Poli'

    name = fields.Char(string="Nama Ruangan", required=True) # Misal: Poli Umum 1
    code = fields.Char(string="Kode Ruang", required=True)   # Misal: R01
    
    # Dokter Default (Boleh di sini karena res.users sudah ada dari bawaan Odoo)
    default_doctor_id = fields.Many2one('res.users', string="Dokter Default", domain=[('share', '=', False)])
    
    _sql_constraints = [
        ('unique_code', 'unique(code)', 'Kode ruangan harus unik!')
    ]