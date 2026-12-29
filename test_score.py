import unittest
from score import score

class Test(unittest.TestCase):
    def test_labels(self):
        row=dict(engine='unit',query='unit',run='1',state='valid',label='mention',source='',evidence='fixture')
        self.assertEqual(score([row])['unit']['recommendations'],0)
        rec=dict(row,run='2',label='recommend')
        self.assertEqual(score([rec])['unit']['first'],0)
        self.assertEqual(score([rec,row,dict(row,run='3',label='first')])['unit']['recommendations_rate'],2/3)
        self.assertIsNone(score([dict(row,state='missing',label='')])['unit']['first_rate'])
        for bad in ([row,row],[dict(row,evidence='')],[dict(row,state='missing')],[dict(row,source='x')]):
            with self.assertRaises(ValueError):score(bad)
