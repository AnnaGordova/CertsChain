function walletRequest(method, params) {
  if (!window.ethereum) throw new Error("Не найден MetaMask. Установите расширение metamask.io и обновите страницу.");
  return window.ethereum.request({ method, params }).catch((e) => {
    throw new Error(e && e.code === 4001 ? "Вы отменили операцию в MetaMask" : (e && e.message) || String(e));
  });
}

const Wallet = {
  async ensure(chainIdNum, wallet) {
    const request = walletRequest;
    const chainId = "0x" + Number(chainIdNum).toString(16);
    if ((await request("eth_chainId")).toLowerCase() !== chainId) {
      await request("wallet_switchEthereumChain", [{ chainId }]).catch(() => {
        throw new Error(`Переключите MetaMask на сеть с chainId ${chainIdNum} (Sepolia)`);
      });
    }
    const [account] = await request("eth_requestAccounts");
    if (account.toLowerCase() !== wallet.toLowerCase()) {
      throw new Error(`В MetaMask выбран аккаунт ${account}, а подписывать нужно кошельком школы ${wallet}. Переключите аккаунт в MetaMask.`);
    }
    return account;
  },

  async send(tx) {
    const account = await Wallet.ensure(tx.chain_id, tx.from_wallet);
    return walletRequest("eth_sendTransaction", [{ from: account, to: tx.to, data: tx.data }]);
  },
};
