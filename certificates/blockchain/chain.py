
from certificates.blockchain.block import Block
from certificates.blockchain.validator import validate_chain


class Blockchain:

    def __init__(self):
        self.chain = []
        self.create_genesis_block()

    def create_genesis_block(self):
        genesis_block = Block(
            index=0,
            transactions=[],
            previous_hash="0" * 64
        )

        self.chain.append(genesis_block)

        return genesis_block

    def get_latest_block(self):
        return self.chain[-1]

    def add_block(self, transactions):
        if not transactions:
            raise ValueError("A block must contain at least one transaction.")

        previous_block = self.get_latest_block()

        new_block = Block(
            index=len(self.chain),
            transactions=transactions,
            previous_hash=previous_block.block_hash
        )

        self.chain.append(new_block)

        return new_block

    def is_chain_valid(self):
        return validate_chain(self.chain)

    def get_chain(self):
        return [
            block.to_dict()
            for block in self.chain
        ]

    def get_chain_length(self):
        return len(self.chain)
