const { getHistoricalRates } = require('dukascopy-node');
(async () => {
  const tests = [
    ['d1 1999-06', { instrument:'xauusd', dates:{from:new Date('1999-06-01'),to:new Date('1999-07-01')}, timeframe:'d1', format:'json' }],
    ['d1 2005', { instrument:'xauusd', dates:{from:new Date('2005-01-01'),to:new Date('2005-02-01')}, timeframe:'d1', format:'json' }],
    ['h1 2008-06', { instrument:'xauusd', dates:{from:new Date('2008-06-01'),to:new Date('2008-06-08')}, timeframe:'h1', format:'json' }],
    ['h1 2003-05', { instrument:'xauusd', dates:{from:new Date('2003-05-05'),to:new Date('2003-05-12')}, timeframe:'h1', format:'json' }],
  ];
  for (const [name,cfg] of tests) {
    try {
      const data = await getHistoricalRates({...cfg, volumes:false, retryCount:2, pauseBetweenRetriesMs:1000, useCache:false});
      console.log(name, 'rows=', data.length, data.length? JSON.stringify(data[0])+' ... '+JSON.stringify(data[data.length-1]) : '');
    } catch(e){ console.log(name,'ERROR',e.message); }
  }
})();
