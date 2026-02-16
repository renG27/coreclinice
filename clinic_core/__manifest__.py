# -*- coding: utf-8 -*-
{
    'name': "Clinic Core & SATUSEHAT",
    'summary': "Pondasi Utama Sistem Klinik & Integrasi SATUSEHAT",
    'description': """
        Module 1: Core System
        =====================
        - Master Data Klinik (Single Tenant)
        - Manajemen Kredensial SATUSEHAT
        - Connector Logic (OAuth2 & Token Management)
        - Manajemen Ruangan & Jam Operasional
        - Base User/Partner Extension
    """,
    'author': "MH",
    'website': "http://www.yourclinic.com",
    'category': 'Medical',
    'version': '18.0.1.0.0',
    'depends': ['base', 'mail', 'web'],
    'data': [
        'security/clinic_security.xml',
        'security/ir.model.access.csv',
        'data/satusehat_data.xml',
        'data/ir_sequence_data.xml', # <-- Pastikan file sequence MRN tadi juga didaftarkan
        'views/clinic_clinic_views.xml',
        'views/clinic_room_views.xml',
        'views/operating_hours_views.xml',
        'views/res_partner_views.xml',
        'views/res_config_settings_views.xml',
        'views/medical_patient_views.xml', # <-- TAMBAHKAN INI (BARU)
        'views/clinic_menus.xml',
    ],
    'application': True,
    'license': 'OPL-1',
}