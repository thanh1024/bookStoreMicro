import os
import requests
from typing import Dict, Optional, Any
from django.core.exceptions import ObjectDoesNotExist
from .models import Customer
from .serializers import CustomerSerializer

CART_SERVICE_URL = os.getenv("CART_SERVICE_URL", "http://cart-service:8000")
INTERNAL_SERVICE_TOKEN = os.getenv("INTERNAL_SERVICE_TOKEN", "bookstore-internal-token")


class CustomerService:
    """Service class for customer-related business logic"""

    @staticmethod
    def updateCustomer(customer_id: int, data: Dict[str, Any]) -> tuple[Optional[Customer], Optional[Dict]]:
        """
        Update customer information
        
        Args:
            customer_id: ID of the customer to update
            data: Dictionary containing fields to update (name, email, phone, address, jobs, etc.)
            
        Returns:
            Tuple of (updated_customer, error_dict)
            - If successful: (Customer instance, None)
            - If error: (None, error_dict)
        """
        try:
            customer = Customer.objects.get(pk=customer_id)
        except Customer.DoesNotExist:
            return None, {"error": "Customer not found"}
        
        serializer = CustomerSerializer(customer, data=data, partial=True)
        if serializer.is_valid():
            updated_customer = serializer.save()
            return updated_customer, None
        else:
            return None, serializer.errors

    @staticmethod
    def updateCart(item_id: Optional[int] = None, customer_id: Optional[int] = None, 
                   cart_item_data: Optional[Dict[str, Any]] = None) -> tuple[Optional[Dict], Optional[Dict]]:
        """
        Update cart item via cart-service API
        
        Args:
            item_id: ID of the cart item to update (direct update)
            customer_id: ID of the customer (will find cart and update first item or create)
            cart_item_data: Dictionary containing cart item data to update
                - For item_id: should contain fields like {"quantity": 2, "book_id": 1}
                - For customer_id: should contain {"book_id": 1, "quantity": 2} to update/add item
            
        Returns:
            Tuple of (response_data, error_dict)
            - If successful: (response_dict, None)
            - If error: (None, error_dict)
        """
        headers = {
            "X-Internal-Token": INTERNAL_SERVICE_TOKEN,
            "Content-Type": "application/json"
        }
        
        if not cart_item_data:
            return None, {"error": "cart_item_data is required"}
        
        try:
            # If item_id is provided, directly update the cart item
            if item_id:
                url = f"{CART_SERVICE_URL}/cart-items/{item_id}/"
                response = requests.patch(url, json=cart_item_data, headers=headers, timeout=5)
            
            # If customer_id is provided, get cart by customer first
            elif customer_id:
                # First get the cart for this customer
                get_url = f"{CART_SERVICE_URL}/carts/{customer_id}/"
                get_response = requests.get(get_url, headers=headers, timeout=5)
                
                if get_response.status_code == 200:
                    cart_info = get_response.json()
                    cart_id = cart_info.get("id")
                    
                    if cart_id:
                        # Get cart items to find matching item
                        items_url = f"{CART_SERVICE_URL}/cart-items/?cart_id={cart_id}"
                        items_response = requests.get(items_url, headers=headers, timeout=5)
                        
                        if items_response.status_code == 200:
                            items = items_response.json()
                            book_id = cart_item_data.get("book_id")
                            
                            # Find existing item with matching book_id
                            existing_item = None
                            for item in items:
                                if item.get("book_id") == book_id:
                                    existing_item = item
                                    break
                            
                            if existing_item:
                                # Update existing item
                                item_id = existing_item.get("id")
                                url = f"{CART_SERVICE_URL}/cart-items/{item_id}/"
                                response = requests.patch(url, json=cart_item_data, headers=headers, timeout=5)
                            else:
                                # Create new item
                                cart_item_data["cart_id"] = cart_id
                                url = f"{CART_SERVICE_URL}/cart-items/"
                                response = requests.post(url, json=cart_item_data, headers=headers, timeout=5)
                        else:
                            return None, {"error": f"Failed to get cart items: {items_response.status_code}"}
                    else:
                        return None, {"error": "Cart ID not found in response"}
                else:
                    return None, {"error": f"Failed to get cart for customer: {get_response.status_code}"}
            else:
                return None, {"error": "Either item_id or customer_id must be provided"}
            
            if response.status_code in [200, 201]:
                return response.json(), None
            else:
                error_data = response.json() if response.content else {"error": "Unknown error"}
                return None, {"error": error_data, "status_code": response.status_code}
                
        except requests.RequestException as e:
            return None, {"error": f"Cart service unavailable: {str(e)}"}
        except Exception as e:
            return None, {"error": f"Unexpected error: {str(e)}"}
