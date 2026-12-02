{
    'name': 'Real Estate',
    'depends': ['base','mail','account'],
    'application': True,
    'data': [
        'security/estate_security.xml',
        'security/ir.model.access.csv',
        'views/estate_property_views.xml',
        'views/estate_menus.xml',
        'views/estate_property_offer_views.xml',
        'views/account_move_views.xml',
        'wizards/estate_property_cancel_wizard_views.xml',

    ]
}