// V22.4.5 - Historical daily temperature fallback
// Retrospective estimates, not original TAF forecasts.

let historicalDailyData = {};
let historicalAirport = null;

const loadForecastAssociations = loadHistoricalTemperatures;

loadHistoricalTemperatures = async function(icao) {
  historicalTemperatures = {};
  historicalDailyData = {};
  historicalAirport = icao;

  const forecastLoaded = await loadForecastAssociations(icao);

  try {
    const r = await fetch(
      'temperature_historical/' +
      encodeURIComponent(icao) + '.json',
      {cache: 'no-cache'}
    );

    if (!r.ok) throw Error(r.status);

    const data = await r.json();

    if (
      data.type !== 'historical_daily_estimate' ||
      data.timezone !== 'UTC' ||
      data.unit !== '°C' ||
      !data.daily
    ) {
      throw Error('Invalid historical daily data');
    }

    if (historicalAirport === icao) {
      historicalDailyData = data.daily;
    }

  } catch(e) {
    console.warn('Historical daily data unavailable', e);
  }

  return forecastLoaded ||
    Object.keys(historicalDailyData).length > 0;
};

function historicalDailyRange(x) {
  if (!x) return null;

  const start = Date.parse(x.start);
  const end = Date.parse(x.end);

  if (
    !Number.isFinite(start) ||
    !Number.isFinite(end) ||
    end <= start ||
    end > Date.now() ||
    end - start > 72 * 3600000
  ) return null;

  const dayMs = 86400000;
  const first = Math.floor(start / dayMs) * dayMs;
  const dates = [];
  const lows = [];
  const highs = [];

  for (let h = first; h < end; h += dayMs) {
    const date = new Date(h).toISOString().slice(0, 10);
    const v = historicalDailyData[date];

    if (
      !v ||
      !Number.isFinite(v.min) ||
      !Number.isFinite(v.max) ||
      v.min > v.max
    ) return null;

    dates.push(date);
    lows.push(v.min);
    highs.push(v.max);
  }

  if (!lows.length) return null;

  return {
    min: Math.min(...lows),
    max: Math.max(...highs),
    source: 'OM Historical',
    type: 'historical_daily_estimate',
    dates: dates,
    detail:
      'Open-Meteo ECMWF IFS historical daily estimates; ' +
      dates.join(', ') +
      ' UTC. Full-day temperatures, not original TAF forecasts.'
  };
}

const originalHistoricalTemperature = historicalTemperature;

historicalTemperature = function(x) {
  const result = originalHistoricalTemperature(x);

  result.daily = (
    result.native.min !== null &&
    result.native.max !== null
  ) || result.model
    ? null
    : historicalDailyRange(x);

  return result;
};

const originalHistoricalTemperatureLine =
  historicalTemperatureLine;

historicalTemperatureLine = function(x) {
  const result = historicalTemperature(x);

  if (!result.daily) {
    return originalHistoricalTemperatureLine(x);
  }

  const d = document.createElement('div');
  d.className = 'historical-temp';

  const t = result.native;
  const h = result.daily;

  if (t.min !== null || t.max !== null) {
    const label = [
      t.min !== null ? 'TN ' + fmtTemp(t.min) : '',
      t.max !== null ? 'TX ' + fmtTemp(t.max) : ''
    ].filter(Boolean).join(' / ');

    const native = tempSpan(
      label + ' · TAF',
      t.min ?? t.max
    );

    native.title = t.detail;
    d.append(native, document.createTextNode(' · '));
  }

  const num = v => (v > 0 ? '+' : '') + v;

  const range = tempSpan(
    num(h.min) + ' / ' + num(h.max) + '°C',
    h.min
  );

  range.title = h.detail;

  d.append(
    range,
    document.createTextNode(' · OM Historical')
  );

  return d;
};
