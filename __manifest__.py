{
    'name': 'Easypaisa Payment Method for Restaurant',
    'author': 'Maheen',
    'category': 'Website',
    'license': 'LGPL-3',
    'version': '1.0',
    'depends': [
        'base',
        'website',
        'payment',
        'website_sale',
    ],
     'data': [
        'security/ir.model.access.csv',
        'data/payment_method_data.xml',
        'views/payment_easypaisa_templates.xml',
        'views/payment_provider_views.xml',
    ],
    'assets': {
        # 'web.assets_frontend': [
        #     '/restaurant/static/src/css/popup.css',
        #     '/restaurant/static/src/js/popup.js',

        # ],
    },
    'installable': True,
    'application': True,
}

