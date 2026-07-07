import { csv } from "d3-fetch";
import { scaleLinear } from "d3-scale";
import React, { useEffect, useState } from "react";
import {
  ComposableMap,
  Geographies,
  Geography,
  Graticule,
  Sphere,
} from "react-simple-maps";

const geoUrl = "/static/util/worldgeo.json";

const colorScale = scaleLinear().domain([-1, 1]).range(["#FF0000", "#00FF00"]);

const ChoroplethMap = ({ onHover }) => {
  const [data, setData] = useState([]);
  const [currYear, setCurrYear] = useState(1995); // 1995 - 2017

  // The CSV is static demo data (see scripts/generate_demo_forex_data.py):
  // fetch it once on mount.
  useEffect(() => {
    let cancelled = false;
    csv("/static/util/forex_prices.csv").then((newData) => {
      if (!cancelled) {
        setData(newData);
      }
    });
    return () => {
      cancelled = true;
    };
  }, []);

  // Cycle through the years on a fixed interval.
  useEffect(() => {
    const interval = setInterval(() => {
      setCurrYear((prevYear) => (prevYear < 2017 ? prevYear + 1 : 1995));
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleMouseEnter = (geo, currentData) => {
    const tooltipText = currentData
      ? `${geo.properties.name}: ${parseFloat(currentData[String(currYear)]).toFixed(3)}`
      : `${geo.properties.name}: N/A`;
    onHover(tooltipText);
  };

  const handleMouseLeave = () => {
    onHover("");
  };

  return (
    <div>
      <ComposableMap
        projectionConfig={{
          rotate: [-10, 0, 0],
          scale: 135,
        }}
      >
        <Sphere stroke="#444444" strokeWidth={0.5} />
        <Graticule stroke="#444444" strokeWidth={0.5} />
        {data.length > 0 && (
          <Geographies geography={geoUrl}>
            {({ geographies }) =>
              geographies.map((geo) => {
                const d = data.find((s) => s.ISO3 === geo.id);
                return (
                  <Geography
                    key={geo.rsmKey}
                    geography={geo}
                    fill={d ? colorScale(+d[String(currYear)]) : "#000"}
                    style={{
                      default: {
                        fill: d ? colorScale(+d[String(currYear)]) : "#000",
                        outline: "none",
                      },
                      hover: {
                        fill: d ? colorScale(+d[String(currYear)]) : "#000",
                        outline: "none",
                        cursor: "crosshair",
                      },
                      pressed: {
                        fill: d ? colorScale(+d[String(currYear)]) : "#000",
                        outline: "none",
                      },
                    }}
                    onMouseEnter={() => handleMouseEnter(geo, d)}
                    onMouseLeave={handleMouseLeave}
                  />
                );
              })
            }
          </Geographies>
        )}
      </ComposableMap>
    </div>
  );
};

export default ChoroplethMap;
