"""Optional evidence manifests only. Bind a trusted authorized tenant before use."""
from hashlib import sha256
from uuid import UUID


class PrivateManifests:
    def __init__(self,client,bucket,tenant,retention_days):
        if not bucket or not isinstance(tenant,UUID) or not 1<=retention_days<=365:
            raise ValueError("storage policy")
        self.client,self.bucket,self.tenant,self.days = client,bucket,tenant,retention_days

    def key(self,owner,id):
        if owner!=self.tenant or not isinstance(id,UUID):
            raise PermissionError("tenant or identifier")
        return f"organizations/{owner}/manifests/{id}.json"

    def put(self,owner,id,raw):
        if not 0<len(raw)<=262144:
            raise ValueError("object size")
        digest = sha256(raw).hexdigest()
        self.client.put_object(Bucket=self.bucket,Key=self.key(owner,id),Body=raw,
            ContentType="application/json",ServerSideEncryption="AES256",IfNoneMatch="*",
            Metadata={"sha256":digest},Tagging=f"retention={self.days}")
        return digest

    def read(self,owner,id,expected):
        obj = self.client.get_object(Bucket=self.bucket,Key=self.key(owner,id))
        with obj["Body"] as stream:
            data = stream.read(262145)
        if len(data)>262144 or sha256(data).hexdigest()!=expected or obj.get("ServerSideEncryption")!="AES256":
            raise ValueError("unverified object")
        return data
