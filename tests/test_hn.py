import unittest
import httpx
import hn

class HNTest(unittest.IsolatedAsyncioTestCase):
    async def test_feed_and_thread(self):
        data={'/v0/topstories.json':[1,2],'/v0/item/1.json':{'id':1,'title':'&lt;Hello&gt;','kids':[3]},'/v0/item/2.json':{'id':2,'dead':True},'/v0/item/3.json':{'id':3,'text':'<p>Need a tool</p>','parent':1,'kids':[4]},'/v0/item/4.json':{'id':4,'text':'reply','parent':3}}
        def handler(req): return httpx.Response(200,json=data[req.url.path])
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
            self.assertEqual((await hn.feed(c,'top',2))[0]['title'],'<Hello>')
            t=await hn.thread(c,1,2,2)
            self.assertEqual([x['depth'] for x in t['comments']],[1,2])
            self.assertEqual((await hn.thread(c,1,0))['comments'],[])
            self.assertEqual((await hn.thread(c,1,30,0))['comments'],[])
    async def test_search(self):
        def handler(req):
            self.assertEqual(req.url.path,'/api/v1/search_by_date')
            self.assertEqual(req.url.params['tags'],'show_hn')
            self.assertIn('points>=5',req.url.params['numericFilters'])
            return httpx.Response(200,json={'nbHits':1,'hits':[{'objectID':'42','title':'Demo'}]})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
            r=await hn.search(c,'demo','show_hn',7,20,'newest',5)
            self.assertEqual(r['hits'][0]['hn_url'],'https://news.ycombinator.com/item?id=42')
