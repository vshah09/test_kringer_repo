
{
    'name': 'EDP Documents',
    'version': '1.0',
    'category': 'Generic Modules/Others',
    'sequence': 25,
    'depends' : ['base','documents'],
   'description': """
        This module will be used to add a obsolete option to job documents.
    """,
    'data': [             
        'views/documents_view.xml',    
    ],
    'demo' : [

    ],
    
    'installable': True,
    'assets': {
        
    },
    'license': 'LGPL-3',
    'installable':True,
    'application':True,
    'auto_install':False
}
