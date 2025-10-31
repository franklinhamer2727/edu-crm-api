db = db.getSiblingDB('edu_crm');

db.createUser({
  user: "root",
  pwd: "root",
  roles: [ { role: "root", db: "edu_crm" } ]
});
