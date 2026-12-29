/* SiteScout sign-in UX regression: always use synthetic intercepted responses. */
const assert = require('node:assert/strict');
const {chromium} = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
(async()=>{
  const browser=await chromium.launch({headless:true});
  try{
    const page=await browser.newPage();
    let status='unconfigured';
    const origin='https://sitescout-qa.example';
    await page.route(origin+'/', async route=>route.fulfill({status:200,contentType:'text/html',body:fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8')}));
    await page.route('**/api/branding', async route=>route.fulfill({status:200,contentType:'application/json',body:'{}'}));
    await page.route('**/api/health', async route=>route.fulfill({status:200,contentType:'application/json',body:'{"status":"ok"}'}));
    await page.route('**/api/capture_login',async route=>{
      const body=route.request().postDataJSON();
      if(body.action==='status'){
        if(status==='unconfigured')return route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({error:'Account database is not configured'})});
        return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify({setup_required:false,user:status==='signed-in'?{username:'qa_operator',role:'operator'}:null})});
      }
      if(body.action==='login'){
        assert.equal(body.username,'qa_operator');
        if(body.password==='correct-pass'){status='signed-in';return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify({ok:true,user:{username:'qa_operator',role:'operator'}})});}
        return route.fulfill({status:401,contentType:'application/json',body:JSON.stringify({error:'Invalid username or password'})});
      }
      if(body.action==='logout'){status='configured';return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify({ok:true})});}
      if(body.action==='change_password'){status='configured';return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify({ok:true,reauth_required:true})});}
      throw Error('Unexpected request '+body.action);
    });
    const response=await page.goto(origin+'/',{waitUntil:'domcontentloaded'});
    assert.equal(response.status(),200);
    assert.equal(await page.locator('#account-access').evaluate(e=>e.open),false,'Sign-in must not dominate home page');
    assert.equal(await page.locator('#url-analysis-form').isVisible(),true);
    assert.equal(await page.locator('#capture-username').isVisible(),false);
    await page.locator('#nav-signin').click();
    await page.locator('#capture-login-status').getByText('Sign-in is unavailable:',{exact:false}).waitFor();
    assert.equal(await page.locator('#capture-login-status').getAttribute('data-error'),'true');
    status='configured';
    await page.locator('#capture-username').fill('qa_operator');
    await page.locator('#capture-password').fill('incorrect-pass');
    await page.locator('#login-submit').click();
    await page.locator('#capture-login-status').getByText('Invalid username or password').waitFor();
    assert.equal(await page.locator('#capture-password').inputValue(),'');
    assert.equal(await page.locator('#account-access').evaluate(e=>e.open),true);
    await page.locator('#capture-password').fill('correct-pass');
    await page.locator('#login-submit').click();
    await page.locator('#capture-login-status').getByText('Signed in as qa_operator.').waitFor();
    assert.equal(await page.locator('#login-credentials').isVisible(),false);
    assert.equal(await page.locator('#capture-logout').isVisible(),true);
    await page.locator('#capture-logout').click();
    await page.locator('#capture-login-status').getByText('Sign in to scan websites.').waitFor();
    assert.equal(await page.locator('#login-credentials').isVisible(),true);
    await page.locator('#capture-password').fill('correct-pass');
    await page.locator('#login-submit').click();
    await page.locator('#password-change-form').waitFor({state:'visible'});
    await page.locator('#account-current-password').fill('correct-pass');
    await page.locator('#account-new-password').fill('replacement-pass-123');
    await page.locator('#password-change-form button').click();
    await page.locator('#capture-login-status').getByText('Password updated.').waitFor();
    assert.equal(await page.locator('#password-change-form').isVisible(),false);
    console.log('PASS: collapsed account access, 503, invalid credentials, login/logout and password change');
  }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
