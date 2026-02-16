from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import datetime
import pytz

class ClinicOperatingHours(models.Model):
    _name = 'clinic.operating.hours'
    _description = 'Jam Operasional Klinik'
    _order = 'day_sequence'

    name = fields.Char(compute='_compute_name')
    
    # 0=Monday, 6=Sunday (Standar Python)
    day_of_week = fields.Selection([
        ('0', 'Senin'),
        ('1', 'Selasa'),
        ('2', 'Rabu'),
        ('3', 'Kamis'),
        ('4', 'Jumat'),
        ('5', 'Sabtu'),
        ('6', 'Minggu'),
    ], string="Hari", required=True)
    
    day_sequence = fields.Integer(string="Urutan", help="Untuk sorting Senin-Minggu")

    # Waktu (Float: 17.5 = 17:30)
    open_time = fields.Float(string="Jam Buka", required=True)
    close_time = fields.Float(string="Jam Tutup", required=True)
    
    is_closed = fields.Boolean(string="Tutup / Libur", default=False)

    _sql_constraints = [
        ('unique_day', 'unique(day_of_week)', 'Jadwal untuk hari ini sudah ada. Silakan edit yang sudah ada.')
    ]

    @api.depends('day_of_week', 'open_time', 'close_time', 'is_closed')
    def _compute_name(self):
        days = dict(self._fields['day_of_week'].selection)
        for rec in self:
            day_name = days.get(rec.day_of_week, '')
            if rec.is_closed:
                rec.name = f"{day_name} (TUTUP)"
            else:
                # Konversi Float ke String Jam (misal 8.5 -> 08:30)
                open_str = '{0:02.0f}:{1:02.0f}'.format(*divmod(rec.open_time * 60, 60))
                close_str = '{0:02.0f}:{1:02.0f}'.format(*divmod(rec.close_time * 60, 60))
                rec.name = f"{day_name} ({open_str} - {close_str})"

    @api.onchange('day_of_week')
    def _onchange_day(self):
        if self.day_of_week:
            self.day_sequence = int(self.day_of_week)

    # --- CORE LOGIC: GATEKEEPER ---
    @api.model
    def check_is_open(self, check_datetime=None):
        """
        Return: (Boolean is_open, String reason)
        Dipanggil oleh Module Queue saat create().
        """
        if not check_datetime:
            check_datetime = datetime.now()
            
        # 1. Konversi ke Timezone Klinik (WIB/WITA/WIT)
        # TODO: Ambil timezone dari setting klinik. Default 'Asia/Jakarta' dulu.
        user_tz = pytz.timezone(self.env.user.tz or 'Asia/Jakarta')
        now_tz = pytz.utc.localize(check_datetime).astimezone(user_tz)
        
        current_day_str = str(now_tz.weekday()) # 0-6
        current_time_float = now_tz.hour + (now_tz.minute / 60.0)

        # 2. Cari Jadwal Hari Ini
        schedule = self.search([('day_of_week', '=', current_day_str)], limit=1)

        if not schedule:
            return False, "Jadwal operasional untuk hari ini belum diatur."

        if schedule.is_closed:
            return False, f"Klinik TUTUP pada hari {dict(self._fields['day_of_week'].selection).get(current_day_str)}."

        # 3. Cek Jam
        if current_time_float < schedule.open_time:
             return False, "Klinik BELUM BUKA. Silakan tunggu jam operasional."
        
        if current_time_float > schedule.close_time:
             return False, "Klinik SUDAH TUTUP."

        return True, "Klinik Buka"