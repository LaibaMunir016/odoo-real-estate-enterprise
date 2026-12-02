from odoo import api, fields, models
from odoo.exceptions import UserError


class EstatePropertyOffer(models.Model):
    _name = "estate.property.offer"
    _description = "Estate Property Offer"

    price = fields.Float(required=True)
    status = fields.Selection(
        selection=[
            ('accepted', 'Accepted'),
            ('refused', 'Refused'),
        ],
        copy=False,
    )
    property_id = fields.Many2one('estate.property', required=True, ondelete='cascade')
    partner_id = fields.Many2one('res.partner', required=True)

    @api.model_create_multi
    def create(self, vals_list):
        offers = super().create(vals_list)
        for offer in offers:
            if offer.property_id.state == 'new':
                offer.property_id.state = 'offer_received'
        return offers

    def action_accept(self):
        for record in self:
            if record.property_id.state == 'sold':
                raise UserError("Cannot accept an offer for an already sold property.")
            # Automatically refuse all other offers on this property
            other_offers = record.property_id.offer_ids - record
            other_offers.write({'status': 'refused'})

            record.status = 'accepted'
            record.property_id.write({
                'state': 'offer_accepted',
                'selling_price': record.price,
                'buyer_id': record.partner_id.id,
            })
        return True

    def action_refuse(self):
        for record in self:
            record.status = 'refused'
        return True