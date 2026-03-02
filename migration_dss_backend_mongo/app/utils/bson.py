from bson import ObjectId

def oid_str(oid: ObjectId) -> str:
    return str(oid)

def str_oid(value: str) -> ObjectId:
    return ObjectId(value)