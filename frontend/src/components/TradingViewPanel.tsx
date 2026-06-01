import { useEffect, useRef } from "react";

type Props = {
  symbol: string;
};

export function TradingViewPanel({ symbol }: Props) {
  const container = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!container.current) {
      return;
    }

    container.current.innerHTML = "";
    const script = document.createElement("script");
    script.src = "https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js";
    script.async = true;
    script.innerHTML = JSON.stringify({
      autosize: true,
      symbol: `FX:${symbol}`,
      interval: "15",
      timezone: "Etc/UTC",
      theme: "dark",
      style: "1",
      locale: "en",
      hide_top_toolbar: false,
      allow_symbol_change: true,
      save_image: false,
      studies: ["STD;Bollinger_Bands", "RSI@tv-basicstudies", "MACD@tv-basicstudies"],
      backgroundColor: "#091723",
      gridColor: "rgba(148,163,184,0.08)"
    });
    container.current.appendChild(script);
  }, [symbol]);

  return <div className="h-[420px] w-full" ref={container} />;
}

