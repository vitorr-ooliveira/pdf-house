from pathlib import Path

import pikepdf


def unlock_pdf(input_path: Path, password: str, output_path: Path) -> None:
    """Remove senha de abertura e/ou restrições de edição/impressão do PDF."""
    try:
        with pikepdf.open(input_path, password=password or "") as pdf:
            pdf.save(output_path)
    except pikepdf.PasswordError:
        raise ValueError(
            "Senha incorreta ou o documento exige a senha de abertura para ser desbloqueado."
        )


def protect_pdf(
    input_path: Path,
    user_password: str,
    owner_password: str,
    allow_print: bool,
    allow_copy: bool,
    output_path: Path,
) -> None:
    """Protege o PDF com criptografia AES-256 (R=6)."""
    if not user_password and not owner_password:
        raise ValueError("Informe uma senha de abertura ou de permissões para proteger o PDF.")

    effective_owner = owner_password or user_password
    perms = pikepdf.Permissions(
        accessibility=True,
        extract=allow_copy,
        modify_annotation=False,
        modify_assembly=False,
        modify_form=False,
        modify_other=False,
        print_highres=allow_print,
        print_lowres=allow_print,
    )
    encryption = pikepdf.Encryption(
        user=user_password or "",
        owner=effective_owner,
        R=6,
        allow=perms,
    )

    with pikepdf.open(input_path) as pdf:
        pdf.save(output_path, encryption=encryption)
