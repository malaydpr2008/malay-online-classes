"use client";

import { useEffect, useState } from "react";

/** A value as an inline SVG QR code (2FA setup, the Telegram link); the encoder is downloaded only when one shows. */
export function QrCode({ value, label }: { value: string; label: string }) {
  const [qr, setQr] = useState<{ size: number; path: string } | null>(null);

  useEffect(() => {
    let alive = true;
    void import("uqr").then(({ encode }) => {
      const { data, size } = encode(value, { ecc: "M", border: 2 });
      let path = "";
      data.forEach((row, y) => row.forEach((dark, x) => dark && (path += `M${x} ${y}h1v1h-1z`)));
      if (alive) setQr({ size, path });
    });
    return () => {
      alive = false;
    };
  }, [value]);

  return (
    <div className="size-52 rounded-lg border border-border bg-white p-2">
      {qr ? (
        <svg role="img" aria-label={label} viewBox={`0 0 ${qr.size} ${qr.size}`} shapeRendering="crispEdges">
          <path d={qr.path} fill="#000" />
        </svg>
      ) : null}
    </div>
  );
}
