const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const fs=require('node:fs');
const path=require('node:path');
(async()=>{
  const browser=await chromium.launch({headless:true});
  try{
    const page=await browser.newPage();
    const origin='https://sitescout-firstvisit.example';
    let setupDone=false,requests=0;
    await page.route(origin+'/',r=>r.fulfill({status:200,contentType:'text/html',body:fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8')}));
    await page.route('**/api/branding',r=>r.fulfill({status:200,contentType:'application/json',body:'{}'}));
    await page.route('**/api/health',r=>r.fulfill({status:200,contentType:'application/json',body:'{}'}));
    await page.route('**/api/capture_login',r=>{
      const body=r.request().postDataJSON();
      if(body.action==='status')return r.fulfill({status:200,contentType:'application/json',body:JSON.stringify({setup_required:!setupDone,user:setupDone?{username:'chosen_admin',role:'owner'}:null})});
      if(body.action==='list')return r.fulfill({status:200,contentType:'application/json',body:JSON.stringify({settings:{capture_enabled:'false',scan_limit:'5'},users:[],audit:[]})});
      if(body.action==='setup'){
        requests++;
        assert.equal(body.username,'chosen_admin');
        assert.equal(body.password,'test-password-123');
        assert.equal(Object.keys(body).length,3);
        setupDone=true;
        return r.fulfill({status:200,contentType:'application/json',body:JSON.stringify({ok:true,user:{username:'chosen_admin',role:'owner'}})});
      }
      throw Error('Unexpected '+body.action);
    });
    await page.goto(origin+'/',{waitUntil:'domcontentloaded'});
    await page.locator('#owner-setup-form').waitFor({state:'visible'});
    assert.equal(await page.locator('#account-access').evaluate(e=>e.open),true);
    assert.equal(await page.locator('#capture-username').isVisible(),false);
    assert.equal(await page.locator('#setup-token').count(),0);
    await page.locator('#owner-username').fill('chosen_admin');
    await page.locator('#owner-password').fill('test-password-123');
    await page.locator('#owner-confirm-password').fill('different-1234');
    await page.locator('#create-owner').click();
    await page.locator('#owner-setup-status').getByText('Passwords do not match').waitFor();
    assert.equal(requests,0);
    await page.locator('#owner-confirm-password').fill('test-password-123');
    await page.locator('#create-owner').click();
    await page.locator('#capture-login-status').getByText('Signed in as chosen_admin.').waitFor();
    assert.equal(requests,1);
    assert.equal(await page.locator('#owner-setup-form').isVisible(),false);
    console.log('PASS first-visit web GUI: chosen credentials, mismatch prevention, owner creation, automatic sign-in');
  }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
