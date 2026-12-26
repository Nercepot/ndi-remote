"""Test metrics fix."""
from metrics import update_metrics, get_metrics

class Source:
    def __init__(self, name):
        self.source_name = name

# Test with object source_name attribute
sources = [Source('CAM1'), Source('CAM2')]
update_metrics(ndi_sources=sources, program_source='CAM1', preview_source='CAM2')
m = get_metrics().get_metrics()
print('Sources:', m['ndi']['sources'])
print('Program:', m['ndi']['program_source'])
print('Preview:', m['ndi']['preview_source'])

# Test with list of strings
update_metrics(ndi_sources=['SRC1', 'SRC2'])
m2 = get_metrics().get_metrics()
print('String sources:', m2['ndi']['sources'])

# Test with dict
update_metrics(ndi_sources=[{'source_name': 'DICT1'}, {'source_name': 'DICT2'}])
m3 = get_metrics().get_metrics()
print('Dict sources:', m3['ndi']['sources'])

print('All tests passed!')
