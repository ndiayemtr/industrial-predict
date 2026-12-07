import { Pipe, PipeTransform } from '@angular/core';
import { displayUserIdentity } from './user-identity';
@Pipe({name:'userIdentity',standalone:true,pure:true})
export class UserIdentityPipe implements PipeTransform {
  transform(id: number | null | undefined, label?: string | null): string { return displayUserIdentity(id,label); }
}
