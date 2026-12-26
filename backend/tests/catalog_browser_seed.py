"""Set up reproducible product tile/price/stock states in an isolated LOCAL grip_test DB only."""
import os, subprocess, urllib.parse
u=urllib.parse.urlparse(os.environ['DATABASE_URL']);assert u.hostname in ['127.0.0.1','localhost'] and u.path=='/grip_test'
sql="""UPDATE products SET merchandising='new' WHERE id='moc';
UPDATE sellable_variants SET active=false WHERE product_id='moc' AND variant_id='dark';
UPDATE inventory SET qty=0 WHERE product_id='noma' AND variant_id='dark';
INSERT INTO promotions(id,name,kind,effect,value,apply_to,target_ids,active)
VALUES(gen_random_uuid(),'Ưu đãi Mộc','automatic','percent',10,'products','["moc"]',true);"""
subprocess.run(['psql','-h',u.hostname,'-p',str(u.port),'-U',u.username,'-d',u.path[1:],'-v','ON_ERROR_STOP=1','-q','-c',sql],check=True)
