from odoo import fields, models
from odoo.exceptions import UserError


class EstatePropertyCancelWizard(models.TransientModel):
    _name = 'estate.property.cancel.wizard'
    _description = 'Property Cancellation Wizard'

    property_id = fields.Many2one(
        'estate.property',
        string='Property',
        required=True,
        readonly=True,
    )
    reason_category = fields.Selection(
        selection=[
            ('buyer_backed_out', 'Buyer Withdrew'),
            ('financing_failed', 'Financing / Mortgage Rejected'),
            ('owner_changed_mind', 'Owner Removed Listing'),
            ('legal_issue', 'Title / Legal Discrepancy'),
            ('other', 'Other'),
        ],
        string='Cancellation Reason',
        required=True,
    )
    notes = fields.Text(string='Detailed Explanation', required=True)

    def action_confirm_cancel(self):
        self.ensure_one()
        prop = self.property_id
        if prop.state == 'sold':
            raise UserError("Sold properties cannot be cancelled.")

        # Refuse any pending offers and cancel the property
        prop.offer_ids.filtered(lambda o: o.status != 'refused').write({'status': 'refused'})
        prop.write({'state': 'cancelled',
            'cancel_reason': self.reason_category,
            'cancel_notes': self.notes,})

        # Log audit trail in Chatter
        reason_label = dict(self._fields['reason_category'].selection).get(self.reason_category)
        prop.message_post(
            body=(
                f"<strong>Property Cancelled</strong><br/>"
                f"<b>Reason:</b> {reason_label}<br/>"
                f"<b>Details:</b> {self.notes}"
            ),
            subtype_xmlid='mail.mt_note',
        )
        return {'type': 'ir.actions.act_window_close'}