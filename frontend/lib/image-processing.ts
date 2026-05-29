export type ImageProcessingOptions = {
  maxBytes?: number;
  maxDimension?: number;
  outputMime?: "image/jpeg";
};

type DecodedImage = {
  width: number;
  height: number;
  draw: (
    ctx: CanvasRenderingContext2D,
    width: number,
    height: number
  ) => void;
  cleanup?: () => void;
};

async function decodeImageToCanvas(file: File): Promise<DecodedImage> {
  try {
    const bitmap = await createImageBitmap(file);

    return {
      width: bitmap.width,
      height: bitmap.height,
      draw: (ctx, width, height) => {
        ctx.drawImage(bitmap, 0, 0, width, height);
      },
      cleanup: () => {
        bitmap.close?.();
      },
    };
  } catch {
    const objectUrl = URL.createObjectURL(file);
    const img = new Image();

    img.decoding = "async";

    await new Promise<void>((resolve, reject) => {
      img.onload = () => resolve();
      img.onerror = () => reject(new Error("Image decode failed"));
      img.src = objectUrl;
    });

    return {
      width: img.naturalWidth || img.width,
      height: img.naturalHeight || img.height,
      draw: (ctx, width, height) => {
        ctx.drawImage(img, 0, 0, width, height);
      },
      cleanup: () => {
        URL.revokeObjectURL(objectUrl);
      },
    };
  }
}

export async function prepareUploadImage(
  file: File,
  options?: ImageProcessingOptions
): Promise<File> {
  const maxBytes = options?.maxBytes ?? 2 * 1024 * 1024;
  const maxDimension = options?.maxDimension ?? 1600;
  const outputMime = options?.outputMime ?? "image/jpeg";

  if (!file.type.startsWith("image/")) {
    return file;
  }

  let decoded: DecodedImage | null = null;

  try {
    decoded = await decodeImageToCanvas(file);

    if (!decoded) {
      return file;
    }

    const scale = Math.min(
      1,
      maxDimension / Math.max(decoded.width, decoded.height)
    );

    let targetWidth = Math.max(
      1,
      Math.round(decoded.width * scale)
    );

    let targetHeight = Math.max(
      1,
      Math.round(decoded.height * scale)
    );

    const encode = async (
      width: number,
      height: number
    ): Promise<Blob | null> => {
      if (!decoded) {
        return null;
      }

      const canvas = document.createElement("canvas");

      canvas.width = width;
      canvas.height = height;

      const ctx = canvas.getContext("2d");

      if (!ctx) {
        return null;
      }

      decoded.draw(ctx, width, height);

      const toBlob = (quality: number) =>
        new Promise<Blob | null>((resolve) => {
          canvas.toBlob(resolve, outputMime, quality);
        });

      let quality = 0.86;

      let blob = await toBlob(quality);

      if (!blob) {
        return null;
      }

      while (blob.size > maxBytes && quality > 0.55) {
        quality -= 0.07;

        blob = await toBlob(quality);

        if (!blob) {
          return null;
        }
      }

      return blob;
    };

    let blob = await encode(targetWidth, targetHeight);

    if (!blob) {
      return file;
    }

    let downscaleAttempts = 0;

    while (blob.size > maxBytes && downscaleAttempts < 3) {
      downscaleAttempts += 1;

      targetWidth = Math.max(
        1,
        Math.round(targetWidth * 0.85)
      );

      targetHeight = Math.max(
        1,
        Math.round(targetHeight * 0.85)
      );

      const next = await encode(targetWidth, targetHeight);

      if (!next) {
        break;
      }

      blob = next;
    }

    const safeNameBase =
      (file.name || "photo")
        .replace(/\.[^/.]+$/, "")
        .slice(0, 50) || "photo";

    return new File([blob], `${safeNameBase}.jpg`, {
      type: outputMime,
    });
  } catch {
    return file;
  } finally {
    decoded?.cleanup?.();
  }
}
