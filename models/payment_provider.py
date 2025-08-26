# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
import logging
import hashlib
import hmac

_logger = logging.getLogger(__name__)


class PaymentProvider(models.Model):
    _inherit = 'payment.provider'

    code = fields.Selection(
        selection_add=[('easypaisa', 'Easypaisa')],
        ondelete={'easypaisa': 'set default'}
    )
    
    # Easypaisa specific fields
    easypaisa_merchant_id = fields.Char(
        string='Merchant ID',
        help='Your Easypaisa Merchant ID',
        groups='base.group_user'
    )
    easypaisa_store_id = fields.Char(
        string='Store ID', 
        help='Your Easypaisa Store ID',
        groups='base.group_user'
    )
    easypaisa_secret_key = fields.Char(
        string='Secret Key',
        help='Your Easypaisa Secret Key for signature generation',
        groups='base.group_user'
    )
    easypaisa_api_url = fields.Char(
        string='API URL',
        default='https://easypaisa.com.pk/easypay/Index.jsf',
        help='Easypaisa API endpoint URL',
        groups='base.group_user'
    )

    def _get_default_payment_method_id(self):
        self.ensure_one()
        if self.code != 'easypaisa':
            return super()._get_default_payment_method_id()
        return self.env.ref('payment_method_restaurant.payment_method_easypaisa').id

    @api.model
    def _get_compatible_providers(self, *args, **kwargs):
        """Override to include Easypaisa in compatible providers."""
        providers = super()._get_compatible_providers(*args, **kwargs)
        return providers

    def _easypaisa_get_api_url(self):
        """Get the appropriate API URL based on environment."""
        self.ensure_one()
        if self.state == 'test':
            return 'https://sandbox.easypaisa.com.pk/easypay/Index.jsf'  # Mock sandbox URL
        return self.easypaisa_api_url or 'https://easypaisa.com.pk/easypay/Index.jsf'

    def _easypaisa_generate_signature(self, values):
        """Generate signature for Easypaisa payment request."""
        self.ensure_one()
        if not self.easypaisa_secret_key:
            return ''
        
        # Create signature string - adjust based on Easypaisa's requirements
        signature_string = f"{values.get('merchantId', '')}{values.get('amount', '')}{values.get('transactionId', '')}{self.easypaisa_secret_key}"
        
        # Generate MD5 hash (adjust hash method as per Easypaisa requirements)
        signature = hashlib.md5(signature_string.encode('utf-8')).hexdigest()
        _logger.info("Generated Easypaisa signature for transaction %s", values.get('transactionId', ''))
        
        return signature

    def _get_specific_rendering_values(self, processing_values):
        """Override to add Easypaisa specific rendering values."""
        res = super()._get_specific_rendering_values(processing_values)
        if self.code != 'easypaisa':
            return res

        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        
        # Build Easypaisa form values
        easypaisa_values = {
            'api_url': self._easypaisa_get_api_url(),
            'merchant_id': self.easypaisa_merchant_id,
            'store_id': self.easypaisa_store_id,
            'amount': f"{processing_values['amount']:.2f}",
            'reference': processing_values['reference'],
            'return_url': f"{base_url}/payment/easypaisa/return",
            'callback_url': f"{base_url}/payment/easypaisa/callback",
            'currency': processing_values.get('currency_code', 'PKR').upper(),
            'description': f"Payment for Order {processing_values.get('reference', '')}",
            'partner_name': processing_values.get('partner_name', ''),
            'partner_email': processing_values.get('partner_email', ''),
            'partner_phone': processing_values.get('partner_phone', ''),
        }
        
        # Generate signature
        signature = self._easypaisa_generate_signature(easypaisa_values)
        if signature:
            easypaisa_values['signature'] = signature
        
        _logger.info("Easypaisa rendering values for transaction %s: %s", 
                    processing_values['reference'], easypaisa_values)
        
        return easypaisa_values

    def easypaisa_form_generate_values(self, values):
        """Generate form values for Easypaisa payment (legacy method)."""
        self.ensure_one()
        
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        
        easypaisa_values = {
            'merchantId': self.easypaisa_merchant_id,
            'storeId': self.easypaisa_store_id,
            'amount': f"{values['amount']:.2f}",
            'transactionId': values['reference'],
            'returnUrl': f"{base_url}/payment/easypaisa/return",
            'callbackUrl': f"{base_url}/payment/easypaisa/callback", 
            'currency': values.get('currency', 'PKR').upper(),
            'description': f"Payment for Order {values.get('reference', '')}",
            'customerName': values.get('partner_name', ''),
            'customerEmail': values.get('partner_email', ''),
            'customerPhone': values.get('partner_phone', ''),
        }
        
        # Generate signature
        signature = self._easypaisa_generate_signature(easypaisa_values)
        if signature:
            easypaisa_values['signature'] = signature
        
        # Add signature/hash if required by Easypaisa
        easypaisa_values.update(values)
        return easypaisa_values

    def easypaisa_get_form_action_url(self):
        """Return the form action URL for Easypaisa."""
        self.ensure_one()
        return self._easypaisa_get_api_url()

    @api.model
    def _get_validation_amount(self):
        """Return the amount to use for validation."""
        return 1.0

    @api.model  
    def _get_validation_currency(self):
        """Return the currency to use for validation."""
        return 'PKR'