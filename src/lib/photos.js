// Shrinks a chosen photo in the browser so it uploads quickly.

/**
 * @param {File} file
 * @returns {Promise<string>} JPEG data URL
 */
export async function shrinkPhoto(file) {
  const picture = await createImageBitmap(file);
  const scale = Math.min(1, 800 / Math.max(picture.width, picture.height));
  const canvas = document.createElement('canvas');
  canvas.width = Math.max(1, Math.round(picture.width * scale));
  canvas.height = Math.max(1, Math.round(picture.height * scale));
  const context = canvas.getContext('2d');
  context.fillStyle = '#fff';
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.drawImage(picture, 0, 0, canvas.width, canvas.height);
  picture.close();
  return canvas.toDataURL('image/jpeg', 0.7);
}
