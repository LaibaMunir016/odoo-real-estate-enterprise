from odoo import api, fields, models, Command
from odoo.exceptions import UserError


class EstateProperty(models.Model):
    _name = "estate.property"
    _description = "Estate Property"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(required=True, tracking=True)
    description = fields.Text()
    date_availability = fields.Date(required=True, tracking=True)
    expected_price = fields.Float(required=True, tracking=True)
    selling_price = fields.Float(readonly=True, copy=False, tracking=True)
    bedrooms = fields.Integer()
    living_area = fields.Integer()
    has_garden = fields.Boolean()
    garden_area = fields.Integer()
    total_area = fields.Integer(compute="_compute_total_area")

    offer_ids = fields.One2many("estate.property.offer", "property_id")
    best_price = fields.Float(compute="_compute_best_price")

    state = fields.Selection(
        selection=[
            ('new', 'New'),
            ('offer_received', 'Offer Received'),
            ('offer_accepted', 'Offer Accepted'),
            ('sold', 'Sold'),
            ('cancelled', 'Cancelled')
        ],
        required=True,
        tracking=True,
        default='new'
    )
    buyer_id = fields.Many2one('res.partner', copy=False, tracking=True)
    property_manager = fields.Many2one('res.users')
    salesperson_id = fields.Many2one(
        'res.users',
        string='Salesperson',
        default=lambda self: self.env.user,
        tracking=True,
    )

    invoice_ids = fields.One2many('account.move', 'property_id', string='Invoices')
    invoice_count = fields.Integer(compute='_compute_invoice_count')
    cancel_reason = fields.Selection(
        selection=[
            ('buyer_backed_out', 'Buyer Withdrew'),
            ('financing_failed', 'Financing / Mortgage Rejected'),
            ('owner_changed_mind', 'Owner Removed Listing'),
            ('legal_issue', 'Title / Legal Discrepancy'),
            ('other', 'Other'),
        ],
        string='Cancellation Reason',
        readonly=True,
        copy=False,
        tracking=True,
    )
    cancel_notes = fields.Text(
        string='Cancellation Details',
        readonly=True,
        copy=False,
    )
    @api.depends('invoice_ids')
    def _compute_invoice_count(self):
        for record in self:
            record.invoice_count = len(record.invoice_ids)

    @api.depends('living_area', 'garden_area')
    def _compute_total_area(self):
        for record in self:
            record.total_area = record.living_area + record.garden_area

    @api.depends('offer_ids.price')
    def _compute_best_price(self):
        for record in self:
            if record.offer_ids:
                record.best_price = max(record.offer_ids.mapped("price"))
            else:
                record.best_price = 0.0

    def sell_property(self):
        for record in self:
            if record.state == 'cancelled':
                raise UserError('Cancelled properties cannot be sold.')
            if not record.buyer_id or record.selling_price <= 0:
                raise UserError('You must accept an offer before marking the property as Sold.')

            record.state = 'sold'

            # Creating a customer invoice in accounting
            self.env['account.move'].create({
                'partner_id': record.buyer_id.id,
                'move_type': 'out_invoice',
                'property_id': record.id,
                'invoice_line_ids': [
                    Command.create({
                        'name': f'Agency Commission (6%) - {record.name}',
                        'quantity': 1.0,
                        'price_unit': record.selling_price * 0.06,
                    }),
                    Command.create({
                        'name': 'Administrative & Legal Processing Fee',
                        'quantity': 1.0,
                        'price_unit': 100.0,
                    }),
                ],
            })

    def action_view_invoices(self):
        # Smart button action to open linked invoices
        self.ensure_one()
        action = self.env['ir.actions.actions']._for_xml_id('account.action_move_out_invoice_type')
        if len(self.invoice_ids) == 1:
            action['views'] = [(self.env.ref('account.view_move_form').id, 'form')]
            action['res_id'] = self.invoice_ids.id
        else:
            action['domain'] = [('id', 'in', self.invoice_ids.ids)]
        return action

    def cancel_property(self):
        self.ensure_one()
        if self.state == 'sold':
            raise UserError('Sold properties cannot be cancelled.')
        return {
            'name': 'Cancel Property',
            'type': 'ir.actions.act_window',
            'res_model': 'estate.property.cancel.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_property_id': self.id},
        }

    _check_expected_price = models.Constraint(
        'CHECK(expected_price > 0)',
        'The expected price must be more than 0'
    )
    _check_name = models.Constraint(
        'UNIQUE(name)',
        'The name must be unique'
    )