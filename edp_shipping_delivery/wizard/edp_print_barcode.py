import json
from ftplib import FTP, error_perm
from odoo import api, models , fields , _
from odoo.exceptions import UserError
import io

class EdpPrintBarcode(models.TransientModel):
    _name = "edp.print.barcode"
    _description = "One method to print barcodes"

    def print_barcode(self, files , directory='Incoming'):
        try:
            ftp = self.ftp_connect()
            self.ensure_directory(ftp, directory)
            self.upload_files(ftp, files)
            ftp.quit()
        except UserError:
            # Raise UserError directly
            raise
        except Exception as e:
            # Generic fallback
            raise UserError(f"Barcode printing failed: {str(e)}")

    def ftp_connect(self):
        try:
            ICP = self.env['ir.config_parameter'].sudo()

            HOSTNAME = ICP.get_param('barcode_ip', '50.115.179.154')
            USERNAME = ICP.get_param('barcode_bartender_username', 'KR.Bartender')
            PASSWORD = ICP.get_param('barcode_bartender_password', 'weldBB778')

            ftp = FTP()
            ftp.encoding = "utf-8"
            ftp = FTP(HOSTNAME, USERNAME, PASSWORD)
            return ftp
        
        except Exception as e:
            raise UserError(f"FTP connection failed: {e}")

    def ensure_directory(self, ftp, dir_name):
        try:
            ftp.cwd(dir_name)
        except error_perm:
            raise UserError(f"Failed to find directory on ftp server '{dir_name}'")

    def upload_files(self, ftp, files):
        # ---------- UPLOAD ----------
        for filecontent, ftp_filename in files:
            try:
                if isinstance(filecontent, str):
                    data = filecontent.encode('utf-8')
                else:
                    data = filecontent

                bio = io.BytesIO(data)
                ftp.storbinary(f"STOR {ftp_filename}", bio)

            except Exception as e:
                # provide the file content as string with file name in the error message for better debugging

                raise UserError(
                    _("Failed to upload file '%s'. \n file data : %s .\nError: %s ")
                    % (str(ftp_filename), str(filecontent), str(e))
                )
