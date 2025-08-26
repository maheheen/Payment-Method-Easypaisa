# -*- coding: utf-8 -*-

import json
import logging
import pprint

from odoo import http
from odoo.http import request
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class EasypaisaController(http.Controller):

    @http.route('/payment/easypaisa/return', type='http', auth='public', methods=['GET', 'POST'], csrf=False, save_session=False)
    def easypaisa_return_from_checkout(self, **data):
        """Handle return from Easypaisa payment gateway"""
        _logger.info("Easypaisa return data: %s", pprint.pformat(data))
        
        try:
            # Process the return data
            if data:
                request.env['payment.transaction'].sudo()._handle_feedback_data('easypaisa', data)
        except ValidationError:
            _logger.exception("Unable to handle Easypaisa return data")

        # Redirect back to shop or payment status page
        return request.redirect('/payment/status')

    @http.route('/payment/easypaisa/callback', type='http', auth='public', methods=['POST'], csrf=False, save_session=False)
    def easypaisa_callback(self, **data):
        """Handle callback/webhook from Easypaisa"""
        _logger.info("Easypaisa callback data: %s", pprint.pformat(data))
        
        try:
            if data:
                request.env['payment.transaction'].sudo()._handle_feedback_data('easypaisa', data)
        except ValidationError:
            _logger.exception("Unable to handle Easypaisa callback data")
            
        # Return success response to Easypaisa
        return "OK"

    @http.route('/payment/easypaisa/test', type='http', auth='public', methods=['GET'], csrf=False)
    def easypaisa_test_payment(self, **kw):
        """Test endpoint to simulate Easypaisa payment response"""
        _logger.info("Easypaisa test payment endpoint called")
        
        # Mock successful payment data
        test_data = {
            'transactionId': kw.get('ref', 'TEST_TXN_123'),
            'status': 'SUCCESS',
            'easypaisaTransactionId': 'EP_' + str(request.env['ir.sequence'].next_by_code('payment.transaction') or '123'),
            'amount': kw.get('amount', '1000'),
            'currency': 'PKR',
            'message': 'Payment completed successfully'
        }
        
        try:
            # Process the test payment
            request.env['payment.transaction'].sudo()._handle_feedback_data('easypaisa', test_data)
            return json.dumps({'status': 'success', 'message': 'Test payment processed', 'data': test_data})
        except Exception as e:
            _logger.exception("Test payment processing failed")
            return json.dumps({'status': 'error', 'message': str(e)})
    @http.route('/payment/easypaisa/test_form', type='http', auth='public', methods=['GET'], csrf=False)
    def easypaisa_test_form(self, **kw):
        """Test endpoint to display Easypaisa payment form"""
        _logger.info("Easypaisa test form endpoint called")
        
        # Mock payment values for testing
        test_values = {
            'api_url': 'https://sandbox.easypaisa.com.pk/easypay/Index.jsf',
            'merchant_id': 'DEMO_MERCHANT_123',
            'store_id': 'DEMO_STORE_456',
            'amount': '1000.00',
            'reference': 'TEST_TXN_' + str(request.env['ir.sequence'].sudo().next_by_code('sale.order') or '123'),
            'return_url': request.httprequest.host_url + 'payment/easypaisa/return',
            'callback_url': request.httprequest.host_url + 'payment/easypaisa/callback',
            'currency': 'PKR',
            'description': 'Test Payment for Easypaisa Integration',
            'partner_name': 'Test Customer',
            'partner_email': 'test@example.com',
            'partner_phone': '+92-300-1234567',
        }
        
        return request.render('payment_method_restaurant.easypaisa_form', test_values)