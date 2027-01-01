export default function FilePicker({
  id,
  label,
  accept,
  file,
  onSelect,
  disabled,
  "aria-required": ariaRequired,
}) {
  return (
    <input
      id={id}
      aria-label={label}
      aria-required={ariaRequired}
      className="file-picker"
      type="file"
      accept={accept}
      disabled={disabled}
      title={file?.name}
      onChange={(event) => {
        const selected = event.target.files[0];
        if (selected) onSelect(selected);
        event.currentTarget.value = "";
      }}
    />
  );
}
