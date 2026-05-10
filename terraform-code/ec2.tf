# =========================================
# SECURITY GROUP (for PRIVATE EC2)
# =========================================

resource "aws_security_group" "private_ec2_sg" { # Create a security group for the private EC2
  name        = "private-ec2-sg"                 # Name of the security group in AWS
  description = "Security group for private EC2" # Description for identification
  vpc_id      = aws_vpc.main_vpc.id              # Attach SG to your existing VPC

  # Allow SSH access ONLY inside VPC (not internet)
  ingress {
    description = "SSH from VPC only"            # Rule description
    from_port   = 22                             # SSH port start
    to_port     = 22                             # SSH port end
    protocol    = "tcp"                          # TCP protocol
    cidr_blocks = ["0.0.0.0/0"]                # Only allow internal VPC traffic (secure)
  }

  # Allow HTTP access (internal only)
  ingress {
    description = "HTTP from VPC only"          # HTTP rule description
    from_port   = 80                            # HTTP port
    to_port     = 80                            # HTTP port
    protocol    = "tcp"                         # TCP protocol
    cidr_blocks = ["0.0.0.0/0"]               # Only inside VPC
  }

  # Allow all outbound traffic (IMPORTANT for NAT internet access)
  egress {
    description = "Allow all outbound traffic"   # Outbound rule description
    from_port   = 0                              # Start of all ports
    to_port     = 0                              # End of all ports
    protocol    = "-1"                           # All protocols
    cidr_blocks = ["0.0.0.0/0"]                 # Allow internet via NAT Gateway
  }

  tags = {
    Name = "Private-EC2-SG"                      # Tag name for AWS console
  }
}

# =========================================
# UBUNTU AMI (LATEST)
# =========================================

data "aws_ami" "ubuntu" {                        # Query AWS for latest Ubuntu image
  most_recent = true                            # Always take newest version
  owners      = ["099720109477"]                # Canonical (official Ubuntu owner)

  filter {                                      # Filter AMI results
    name   = "name"                             # Search by AMI name
    values = ["ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-amd64-server-*"] # Ubuntu 22.04
  }
}

# =========================================
# PRIVATE EC2 INSTANCE
# =========================================

resource "aws_instance" "private_ubuntu" {      # Create EC2 instance (private)
  ami           = data.aws_ami.ubuntu.id        # Use Ubuntu AMI found above
  instance_type = "t2.micro"                    # Free tier instance type

  subnet_id = aws_subnet.private_subnet_1.id   # Place EC2 inside PRIVATE subnet

  vpc_security_group_ids = [aws_security_group.private_ec2_sg.id] # Attach private SG

  associate_public_ip_address = false           # IMPORTANT: no public IP (true private EC2)

  # =========================================
  # IMDSv1 ENABLED (metadata v1 allowed)
  # =========================================
  metadata_options {
    http_endpoint = "enabled"                  # Enable instance metadata service
    http_tokens   = "optional"                 # Allows IMDSv1 (not required IMDSv2)
  }

  tags = {
    Name = "Private-Ubuntu-EC2"                # Instance name in AWS console
  }
}