import requests
import json
import logging
from datetime import datetime, timedelta
from odoo import models, api, fields, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

class SatuSehatConnector(models.AbstractModel):
    _name = 'satusehat.connector'
    _description = 'Abstract Connector for SATUSEHAT API'

    # --- KONSTANTA URL ---
    # Sesuai Dokumentasi Kemenkes
    AUTH_URL_DEV = "https://api-satusehat-stg.dto.kemkes.go.id/oauth2/v1/accesstoken"
    AUTH_URL_PROD = "https://api-satusehat.kemkes.go.id/oauth2/v1/accesstoken"
    
    BASE_URL_DEV = "https://api-satusehat-stg.dto.kemkes.go.id"
    BASE_URL_PROD = "https://api-satusehat.kemkes.go.id"

    def _get_api_url(self, endpoint):
        """Helper untuk menyusun URL lengkap berdasarkan Env"""
        ICPS = self.env['ir.config_parameter'].sudo()
        env_type = ICPS.get_param('satusehat.env', 'dev')
        base_url = self.BASE_URL_PROD if env_type == 'prod' else self.BASE_URL_DEV
        
        # Bersihkan slash berlebih
        return f"{base_url.rstrip('/')}/{endpoint.lstrip('/')}"

    def _get_auth_url(self):
        ICPS = self.env['ir.config_parameter'].sudo()
        env_type = ICPS.get_param('satusehat.env', 'dev')
        return self.AUTH_URL_PROD if env_type == 'prod' else self.AUTH_URL_DEV

    def _authenticate(self, force_refresh=False):
        """
        Melakukan request token ke SATUSEHAT.
        Return: (Boolean Success, String Message/Token)
        """
        ICPS = self.env['ir.config_parameter'].sudo()
        
        # 1. Ambil Kredensial
        client_id = ICPS.get_param('satusehat.client_id')
        client_secret = ICPS.get_param('satusehat.client_secret')

        if not client_id or not client_secret:
            return False, "Client Key atau Secret Key belum dikonfigurasi."

        # 2. Cek Token Cache (jika tidak force refresh)
        if not force_refresh:
            stored_token = ICPS.get_param('satusehat.access_token')
            expiry_str = ICPS.get_param('satusehat.token_expiry')
            
            if stored_token and expiry_str:
                expiry_date = fields.Datetime.from_string(expiry_str)
                # Beri buffer 5 menit sebelum expired untuk aman
                if datetime.now() < (expiry_date - timedelta(minutes=5)):
                    return True, stored_token

        # 3. Request Token Baru (Client Credentials Flow)
        url = self._get_auth_url()
        payload = {
            'client_id': client_id,
            'client_secret': client_secret
        }
        # Content-Type application/x-www-form-urlencoded
        headers = {'Content-Type': 'application/x-www-form-urlencoded'}

        try:
            # Dokumentasi minta form-urlencoded, jadi pakai 'data'
            response = requests.post(url + "?grant_type=client_credentials", data=payload, headers=headers, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            access_token = data.get('access_token')
            expires_in = int(data.get('expires_in', 3600)) # Default 1 jam

            if access_token:
                # Simpan Token & Waktu Expired
                expiry_time = datetime.now() + timedelta(seconds=expires_in)
                ICPS.set_param('satusehat.access_token', access_token)
                ICPS.set_param('satusehat.token_expiry', fields.Datetime.to_string(expiry_time))
                
                _logger.info("SATUSEHAT: Token Refreshed Successfully")
                return True, access_token
            else:
                return False, "Response tidak memiliki access_token"

        except requests.exceptions.RequestException as e:
            error_msg = f"Connection Error: {str(e)}"
            if hasattr(e, 'response') and e.response:
                error_msg += f" | Body: {e.response.text}"
            _logger.error(f"SATUSEHAT Auth Failed: {error_msg}")
            return False, error_msg

    def _api_request(self, method, endpoint, payload=None, params=None):
        """
        Fungsi Generik untuk call API (GET, POST, PUT)
        Otomatis handle Auth Header.
        """
        # 1. Pastikan Auth Aman
        success, token_or_msg = self._authenticate()
        if not success:
            raise UserError(f"Gagal Autentikasi SATUSEHAT: {token_or_msg}")
        
        token = token_or_msg
        url = self._get_api_url(endpoint)
        
        # 2. Header Standar SATUSEHAT
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }

        try:
            if method.upper() == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=15)
            elif method.upper() == 'POST':
                response = requests.post(url, headers=headers, json=payload, timeout=15)
            elif method.upper() == 'PUT':
                response = requests.put(url, headers=headers, json=payload, timeout=15)
            else:
                raise UserError(f"Method {method} belum didukung.")

            # 3. Error Handling
            # Tangkap error 401 (Unauthorized) spesifik -> Refresh token paksa
            if response.status_code == 401:
                _logger.warning("SATUSEHAT: 401 Unauthorized. Mencoba refresh token sekali lagi...")
                success_retry, new_token = self._authenticate(force_refresh=True)
                if success_retry:
                    headers['Authorization'] = f'Bearer {new_token}'
                    if method.upper() == 'GET':
                        response = requests.get(url, headers=headers, params=params, timeout=15)
                    elif method.upper() == 'POST':
                        response = requests.post(url, headers=headers, json=payload, timeout=15)
            
            # Raise error jika status code >= 400
            response.raise_for_status()
            
            return response.json()

        except requests.exceptions.RequestException as e:
            error_msg = f"API Request Error ({endpoint}): {str(e)}"
            if hasattr(e, 'response') and e.response is not None:
                try:
                    err_json = e.response.json()
                    # Parsing Resource OperationOutcome dari SatuSehat
                    if 'issue' in err_json:
                         details = err_json['issue'][0].get('details', {})
                         diagnostics = err_json['issue'][0].get('diagnostics', '')
                         error_msg = f"SATUSEHAT Error: {details.get('text', 'Unknown')} | {diagnostics}"
                except:
                    error_msg += f" | Response: {e.response.text}"
            
            _logger.error(error_msg)
            raise UserError(error_msg)