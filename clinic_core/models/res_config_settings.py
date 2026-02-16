from odoo import models, fields, api

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # --- Kredensial SATUSEHAT (Disimpan di System Parameters) ---
    satusehat_client_id = fields.Char(
        string="Client Key",
        config_parameter='satusehat.client_id',
        help="Client Key dari Portal SATUSEHAT (Dev/Prod)"
    )
    satusehat_client_secret = fields.Char(
        string="Secret Key",
        config_parameter='satusehat.client_secret',
        help="Secret Key dari Portal SATUSEHAT"
    )
    satusehat_org_id = fields.Char(
        string="Organization ID",
        config_parameter='satusehat.org_id',
        help="ID Organisasi Fasyankes Anda di SATUSEHAT"
    )
    
    # Environment Switch
    satusehat_environment = fields.Selection([
        ('dev', 'Sandbox / Development'),
        ('prod', 'Production'),
    ], string="Environment", default='dev', config_parameter='satusehat.env')

    # Tombol Test Connection
    def action_test_satusehat_connection(self):
        """
        Action button di view settings untuk tes koneksi manual.
        Memanggil fungsi auth di connector.
        """
        self.ensure_one()
        # Kita panggil Connector (Abstract Model)
        connector = self.env['satusehat.connector']
        # Paksa refresh token untuk tes validitas kredensial
        success, message = connector._authenticate(force_refresh=True)
        
        if success:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Koneksi Berhasil!',
                    'message': f'Token berhasil didapatkan. {message}',
                    'type': 'success',
                    'sticky': False,
                }
            }
        else:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Koneksi Gagal',
                    'message': f'Gagal terhubung: {message}',
                    'type': 'danger',
                    'sticky': True,
                }
            }