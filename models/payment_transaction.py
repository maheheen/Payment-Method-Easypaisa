# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)


class PaymentTransaction(models.Model):
    _inherit = 'payment.transaction'

    # Easypaisa specific fields
    easypaisa_transaction_id = fields.Char(
        string='Easypaisa Transaction ID',
        help='Transaction ID from Easypaisa'
    )
    easypaisa_payment_status = fields.Char(
        string='Easypaisa Payment Status',
        help='Payment status returned by Easypaisa'
    )

    def _get_specific_rendering_values(self, processing_values):
        """Override to add Easypaisa specific rendering values."""
        res = super()._get_specific_rendering_values(processing_values)
        if self.code != 'easypaisa':
            return res

        rendering_values = {
            'api_url': self.provider_id.easypaisa_get_form_action_url(),
            'merchant_id': self.provider_id.easypaisa_merchant_id,
            'store_id': self.provider_id.easypaisa_store_id,
        }
        return rendering_values

    def _get_tx_from_feedback_data(self, provider, data):
        """Override to handle Easypaisa feedback data.""" 
        if provider != 'easypaisa':
            return super()._get_tx_from_feedback_data(provider, data)
            
        reference = data.get('transactionId')
        if not reference:
            error_msg = _('Easypaisa: received data with missing transaction reference')
            _logger.info(error_msg)
            raise ValidationError(error_msg)

        tx = self.search([('reference', '=', reference), ('provider_code', '=', 'easypaisa')])
        if not tx or len(tx) > 1:
            error_msg = _('Easypaisa: received data for reference %s') % reference
            if not tx:
                error_msg += _('; no order found')
            else:
                error_msg += _('; multiple orders found')
            _logger.info(error_msg)
            raise ValidationError(error_msg)

        return tx

    def _process_feedback_data(self, data):
        """Override to process Easypaisa feedback data."""
        super()._process_feedback_data(data)
        if self.provider_code != 'easypaisa':
            return

        self.easypaisa_transaction_id = data.get('easypaisaTransactionId', '')
        self.easypaisa_payment_status = data.get('status', '')

        # Mock status handling for testing
        status = data.get('status', '').upper()
        if status in ['SUCCESS', 'COMPLETED', 'PAID']:
            self._set_done()
        elif status in ['FAILED', 'CANCELLED', 'ERROR']:
            self._set_error("Payment failed: %s" % data.get('message', 'Unknown error'))
        else:
            self._set_pending()

        return self.state