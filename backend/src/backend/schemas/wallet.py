from pydantic import BaseModel, Field


class NonceRequest(BaseModel):
    address: str = Field(pattern=r"^0x[a-fA-F0-9]{40}$")


class NonceResponse(BaseModel):
    nonce: str
    expires_in: int


class VerifyRequest(BaseModel):
    address: str = Field(pattern=r"^0x[a-fA-F0-9]{40}$")
    signature: str


class WalletPublic(BaseModel):
    id: str
    address: str
    chain_id: int
    is_primary: bool

    @classmethod
    def from_doc(cls, doc) -> "WalletPublic":
        return cls(
            id=str(doc.id),
            address=doc.address,
            chain_id=doc.chain_id,
            is_primary=doc.is_primary,
        )