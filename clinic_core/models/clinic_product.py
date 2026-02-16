from odoo import models, fields, api

class ClinicProduct(models.Model):
    _name = 'clinic.product'
    _description = 'Data Obat, Alat Kesehatan & Jasa'
    _inherit = ['mail.thread']

    name = fields.Char(string="Nama Produk", required=True, tracking=True)
    
    type = fields.Selection([
        ('product', 'Barang (Storable)'), 
        ('service', 'Jasa (Service)')
    ], string="Tipe", required=True, default='product')
    
    price = fields.Float(string="Harga Jual (Satuan)", required=True, tracking=True)
    cost = fields.Float(string="Harga Beli (Estimasi)")
    
    # Satuan
    uom = fields.Char(string="Satuan Jual (Ecer)", default="Pcs")
    purchase_uom = fields.Char(string="Satuan Beli (Grosir)")
    purchase_ratio = fields.Integer(string="Isi per Kemasan", default=1)
    
    # Stok Simple
    qty_available = fields.Float(string="Stok Saat Ini (Eceran)", readonly=True, default=0, tracking=True)
    
    active = fields.Boolean(default=True)

    # Integrasi
    vaccine_id = fields.Many2one('medical.vaccine', string="Link Master Vaksin")
    kfa_code = fields.Char(string="Kode KFA (Kemenkes)")
    icd9_cm_code = fields.Char(string="Kode ICD-9-CM")
    
    _sql_constraints = [
        ('check_qty', 'CHECK(qty_available >= 0)', 'Stok tidak boleh minus!'),
        ('check_ratio', 'CHECK(purchase_ratio > 0)', 'Rasio kemasan minimal 1!')
    ]