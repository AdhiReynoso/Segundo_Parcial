const apiMarketData = 'https://api.marketdata.app/v1/stocks/quotes/?token=R1JJNHFlaGl0QTdibmpuN1JzRmJmTnpOM0Q4WC1BWHJwUXpTV1ZCdl9xTT0&symbols=AAPL,META,MSFT,TSLA,IBM';

export const apiStocks = {
  // GET: Obtener la lista de precios de los símbolos
  getStockQuote: async () => {
      const response = await fetch(apiMarketData,{
	  method: 'GET'});
      
      if (!response.ok) throw new Error('Error al obtener datos');
      return await response.json();
  }
};

